from io import BytesIO
from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    send_file,
)
from werkzeug.utils import secure_filename
from botocore.exceptions import ClientError, NoCredentialsError
from app.s3_service import (
    upload_file_to_s3,
    list_s3_files,
    get_s3_file_stream,
    delete_file_from_s3,
)

main = Blueprint("main", __name__)


@main.route("/")
def home():
    try:
        file_list, total_bytes, total_storage = list_s3_files()
    except (ClientError, NoCredentialsError, ValueError) as e:
        flash(f"AWS S3 connection error: {e}", "error")
        file_list, total_bytes, total_storage = [], 0, "0 Bytes"

    return render_template(
        "index.html",
        files=file_list,
        total_files=len(file_list),
        total_storage=total_storage,
        total_bytes=total_bytes,
    )


@main.route("/upload", methods=["POST"])
def upload_file():
    if "file" not in request.files:
        flash("No file selected.", "error")
        return redirect(url_for("main.home"))

    file = request.files["file"]

    if file.filename == "":
        flash("Please select a file.", "error")
        return redirect(url_for("main.home"))

    filename = secure_filename(file.filename)

    if not filename:
        flash("Invalid filename.", "error")
        return redirect(url_for("main.home"))

    try:
        upload_file_to_s3(file, filename)
        flash(f"'{filename}' uploaded to AWS S3 successfully!", "success")
    except (ClientError, NoCredentialsError, ValueError) as e:
        flash(f"Upload failed: {e}", "error")

    return redirect(url_for("main.home"))


@main.route("/download/<path:filename>")
def download_file(filename):
    safe_name = secure_filename(filename)

    try:
        body, content_type = get_s3_file_stream(safe_name)
        file_data = BytesIO(body.read())
        return send_file(
            file_data,
            mimetype=content_type,
            as_attachment=True,
            download_name=safe_name,
        )
    except ClientError:
        flash("File not found in S3.", "error")
        return redirect(url_for("main.home"))


@main.route("/delete/<path:filename>", methods=["POST"])
def delete_file(filename):
    safe_name = secure_filename(filename)

    try:
        delete_file_from_s3(safe_name)
        flash(f"'{safe_name}' deleted from S3.", "success")
    except (ClientError, NoCredentialsError, ValueError) as e:
        flash(f"Delete failed: {e}", "error")

    return redirect(url_for("main.home"))


@main.app_errorhandler(413)
def file_too_large(error):
    flash("File exceeds the 10 MB upload limit.", "error")
    return redirect(url_for("main.home"))