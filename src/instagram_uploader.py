import time
from pathlib import Path
from typing import List
import boto3
import requests

GRAPH_API_VERSION = "v21.0"


def _get_r2_client(account_id: str, access_key: str, secret_key: str):
    return boto3.client(
        "s3",
        endpoint_url=f"https://{account_id}.r2.cloudflarestorage.com",
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        region_name="auto",
    )


def upload_to_r2(
    video_path: Path,
    account_id: str,
    access_key: str,
    secret_key: str,
    bucket_name: str,
    public_base_url: str,
) -> tuple[str, str]:
    object_key = f"reels/{video_path.name}"
    s3 = _get_r2_client(account_id, access_key, secret_key)
    s3.upload_file(
        str(video_path),
        bucket_name,
        object_key,
        ExtraArgs={"ContentType": "video/mp4"},
    )
    public_url = f"{public_base_url.rstrip('/')}/{object_key}"
    print(f"[InstagramUploader] Hosted video on R2: {public_url}")
    return object_key, public_url


def delete_from_r2(account_id: str, access_key: str, secret_key: str, bucket_name: str, object_key: str) -> None:
    s3 = _get_r2_client(account_id, access_key, secret_key)
    s3.delete_object(Bucket=bucket_name, Key=object_key)
    print(f"[InstagramUploader] Cleaned up temporary R2 object: {object_key}")


def upload_to_instagram_reels(
    video_path: Path,
    caption: str,
    hashtags: List[str],
    ig_user_id: str,
    access_token: str,
    r2_account_id: str,
    r2_access_key: str,
    r2_secret_key: str,
    r2_bucket: str,
    r2_public_base_url: str,
    delete_after_publish: bool = True,
) -> str:
    if not all([ig_user_id, access_token, r2_account_id, r2_access_key, r2_secret_key, r2_bucket, r2_public_base_url]):
        raise ValueError("Missing Instagram Graph API or Cloudflare R2 credentials in .env")

    object_key, video_url = upload_to_r2(
        video_path=video_path,
        account_id=r2_account_id,
        access_key=r2_access_key,
        secret_key=r2_secret_key,
        bucket_name=r2_bucket,
        public_base_url=r2_public_base_url,
    )

    try:
        full_caption = f"{caption.strip()}\n\n{' '.join(hashtags)}"

        # Step 1: Create Reels media container
        create_url = f"https://graph.facebook.com/{GRAPH_API_VERSION}/{ig_user_id}/media"
        create_resp = requests.post(
            create_url,
            data={
                "media_type": "REELS",
                "video_url": video_url,
                "caption": full_caption,
                "share_to_feed": "true",
                "access_token": access_token,
            },
            timeout=30,
        )
        create_data = create_resp.json()
        if "id" not in create_data:
            raise RuntimeError(f"Instagram container creation failed: {create_data}")
        creation_id = create_data["id"]
        print(f"[InstagramUploader] Created media container: {creation_id}")

        # Step 2: Poll until Instagram finishes processing the video
        status_url = f"https://graph.facebook.com/{GRAPH_API_VERSION}/{creation_id}"
        for attempt in range(36):  # Up to 3 minutes
            time.sleep(5)
            status_resp = requests.get(
                status_url,
                params={"fields": "status_code,status", "access_token": access_token},
                timeout=20,
            ).json()
            code = status_resp.get("status_code")
            print(f"[InstagramUploader] Processing status ({attempt + 1}/36): {code}")
            if code == "FINISHED":
                break
            if code == "ERROR":
                raise RuntimeError(f"Instagram processing error: {status_resp}")
        else:
            raise TimeoutError("Instagram took too long to process the Reel.")

        # Step 3: Publish the container
        publish_url = f"https://graph.facebook.com/{GRAPH_API_VERSION}/{ig_user_id}/media_publish"
        pub_resp = requests.post(
            publish_url,
            data={"creation_id": creation_id, "access_token": access_token},
            timeout=30,
        ).json()
        if "id" not in pub_resp:
            raise RuntimeError(f"Instagram publish failed: {pub_resp}")

        media_id = pub_resp["id"]
        print(f"[InstagramUploader] Published Instagram Reel! Media ID: {media_id}")
        return media_id
    finally:
        if delete_after_publish:
            try:
                delete_from_r2(r2_account_id, r2_access_key, r2_secret_key, r2_bucket, object_key)
            except Exception as exc:
                print(f"[InstagramUploader] Warning: R2 cleanup failed: {exc}")
