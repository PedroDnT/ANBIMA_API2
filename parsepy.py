
import sys
from api.index import create_app

# Run the ANBIMA XLSX API if --serve is provided as a command-line argument.




if __name__ == "__main__":
    if "--serve" in sys.argv:

        app = create_app()
        app.run(host="0.0.0.0", port=8000, debug=False)
        raise SystemExit(0)
    

    print({"status": "error", "message": "Use --serve to run the ANBIMA XLSX API."})


