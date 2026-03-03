from http.server import BaseHTTPRequestHandler
import cgi
import io
import traceback

import pandas as pd

from styled_homepage import generate_reports_zip_from_df


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            # Expect a multipart/form-data POST with a single file field named "file"
            content_type = self.headers.get("Content-Type", "") or ""
            if not content_type.startswith("multipart/form-data"):
                self.send_response(400)
                self.send_header("Content-Type", "text/plain")
                self.end_headers()
                self.wfile.write(b"Expected multipart/form-data upload.")
                return

            content_length = int(self.headers.get("Content-Length", "0") or "0")

            form = cgi.FieldStorage(
                fp=self.rfile,
                headers=self.headers,
                environ={
                    "REQUEST_METHOD": "POST",
                    "CONTENT_TYPE": content_type,
                    "CONTENT_LENGTH": str(content_length),
                },
                keep_blank_values=True,
            )

            file_item = form["file"] if "file" in form else None

            if file_item is None or not getattr(file_item, "file", None):
                self.send_response(400)
                self.send_header("Content-Type", "text/plain")
                self.end_headers()
                self.wfile.write(
                    b"No file uploaded (field name should be 'file')."
                )
                return

            excel_bytes = file_item.file.read()
            buffer = io.BytesIO(excel_bytes)

            try:
                df = pd.read_excel(buffer)
                df.columns = df.columns.str.strip()
            except Exception as exc:
                self.send_response(400)
                self.send_header("Content-Type", "text/plain")
                self.end_headers()
                self.wfile.write(
                    f"Failed to read Excel file: {exc}".encode("utf-8")
                )
                return

            zip_bytes = generate_reports_zip_from_df(df)

            self.send_response(200)
            self.send_header("Content-Type", "application/zip")
            self.send_header(
                "Content-Disposition",
                'attachment; filename="sports_spark_reports.zip"',
            )
            self.end_headers()
            self.wfile.write(zip_bytes)

        except Exception:
            # Catch-all for debugging function errors on Vercel
            tb = traceback.format_exc()
            self.send_response(500)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(f"Internal server error:\n{tb}".encode("utf-8"))

