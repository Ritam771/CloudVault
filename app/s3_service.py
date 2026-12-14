
import os
import boto3


def get_s3_client():
    region = os.environ.get("AWS_DEFAULT_REGION", "ap-south-1")
    return boto3.client("s3", region_name=region)


def get_bucket_name():
    bucket_name = os.environ.get("S3_BUCKET_NAME")

    if not bucket_name:
        raise ValueError("S3_BUCKET_NAME environment variable is not set.")

    return bucket_name


def format_size(size_bytes):
    if size_bytes == 0:
        return "0 Bytes"

    units = ["Bytes", "KB", "MB", "GB"]
    i = 0
    size = float(size_bytes)

    while size >= 1024 and i < len(units) - 1:
        size /= 1024
        i += 1

    return f"{size:.2f} {units[i]}"


def upload_file_to_s3(file_obj, filename):
    s3 = get_s3_client()
    bucket = get_bucket_name()

    content_type = file_obj.content_type or "application/octet-stream"

    s3.upload_fileobj(
        file_obj,
        bucket,
        filename,
        ExtraArgs={"ContentType": content_type},
    )


def list_s3_files():
    s3 = get_s3_client()
    bucket = get_bucket_name()

    response = s3.list_objects_v2(Bucket=bucket)

    files = []
    total_bytes = 0

    for obj in response.get("Contents", []):
        key = obj["Key"]
        size_bytes = obj["Size"]
        last_modified = obj["LastModified"]

        total_bytes += size_bytes

        ext = os.path.splitext(key)[1].upper().lstrip(".") or "FILE"

        files.append({
            "name": key,
            "type": ext,
            "size_bytes": size_bytes,
            "size": format_size(size_bytes),
            "modified": last_modified.strftime("%Y-%m-%d %H:%M"),
            "timestamp": last_modified.timestamp(),
        })

    files.sort(key=lambda x: x["timestamp"], reverse=True)

    return files, total_bytes, format_size(total_bytes)


def get_s3_file_stream(filename):
    s3 = get_s3_client()
    bucket = get_bucket_name()

    response = s3.get_object(Bucket=bucket, Key=filename)

    return response["Body"], response.get(
        "ContentType", "application/octet-stream"
    )


def delete_file_from_s3(filename):
    s3 = get_s3_client()
    bucket = get_bucket_name()

    s3.delete_object(Bucket=bucket, Key=filename)
