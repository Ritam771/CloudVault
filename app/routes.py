import os
from datetime import datetime
from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    current_app,
    send_from_directory,
)
from werkzeug.utils import secure_filename

main = Blueprint("main", __name__)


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


@main.route("/")
def home():
    upload_folder = current_app.config["UPLOAD_FOLDER"]
    file_list = []
    total_bytes = 0

    for filename in os.listdir(upload_folder):
        filepath = os.path.join(upload_folder, filename)
        if os.path.isfile(filepath):
            stats = os.stat(filepath)
            total_bytes += stats.st_size
            ext = os.path.splitext(filename)[1].upper().lstrip(".") or "FILE"
            modified = datetime.fromtimestamp(stats.st_mtime).strftime("%Y-%m-%d %H:%M")

            file_list.append({
                "name": filename,
                "type": ext,
                "size_bytes": stats.st_size,
                "size": format_size(stats.st_size),
                "modified": modified,
                "timestamp": stats.st_mtime,
            })

    # Sort newest first so Recent Files shows latest uploads on top
    file_list.sort(key=lambda x: x["timestamp"], reverse=True)

    return render_template(
        "index.html",
        files=file_list,
        total_files=len(file_list),
        total_storage=format_size(total_bytes),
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

    upload_path = os.path.join(current_app.config["UPLOAD_FOLDER"], filename)
    file.save(upload_path)

    flash(f"'{filename}' uploaded successfully!", "success")
    return redirect(url_for("main.home"))


@main.route("/download/<path:filename>")
def download_file(filename):
    safe_name = secure_filename(filename)
    upload_folder = current_app.config["UPLOAD_FOLDER"]
    file_path = os.path.join(upload_folder, safe_name)

    if not os.path.isfile(file_path):
        flash("File not found.", "error")
        return redirect(url_for("main.home"))

    # as_attachment=True forces browser download instead of opening inline
    return send_from_directory(upload_folder, safe_name, as_attachment=True)


@main.route("/delete/<path:filename>", methods=["POST"])
def delete_file(filename):
    safe_name = secure_filename(filename)
    upload_folder = current_app.config["UPLOAD_FOLDER"]
    file_path = os.path.join(upload_folder, safe_name)

    if os.path.isfile(file_path):
        os.remove(file_path)
        flash(f"'{safe_name}' deleted permanently.", "success")
    else:
        flash("File not found.", "error")

    return redirect(url_for("main.home"))


@main.app_errorhandler(413)
def file_too_large(error):
    flash("File exceeds the 10 MB upload limit.", "error")
    return redirect(url_for("main.home"))