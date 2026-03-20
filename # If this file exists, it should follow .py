# If this file exists, it should follow this structure:

from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

app = Flask(__name__)

# Consistent error response structure
@app.errorhandler(HTTPException)
def handle_http_error(e):
    return jsonify({
        "error": {
            "code": e.name,
            "message": e.description
        }
    }), e.code

@app.errorhandler(Exception)
def handle_generic_error(e):
    # Never expose internal errors
    return jsonify({
        "error": {
            "code": "INTERNAL_ERROR",
            "message": "An unexpected error occurred"
        }
    }), 500

# Example RESTful endpoint
@app.route('/v1/resources', methods=['GET'])
def list_resources():
    # Query parameters for filtering, sorting, pagination
    page = request.args.get('page', 1, type=int)
    limit = request.args.get('limit', 50, type=int)
    
    # Return consistent response structure
    return jsonify({
        "data": [],
        "pagination": {
            "page": page,
            "limit": limit,
            "total": 0,
            "pages": 0
        }
    }), 200