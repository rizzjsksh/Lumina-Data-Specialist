import traceback
import sys

with open("traceback_full.txt", "w") as f:
    try:
        from app.main import app
        f.write("IMPORT_OK\n")
    except BaseException:
        f.write(traceback.format_exc())
        sys.exit(1)