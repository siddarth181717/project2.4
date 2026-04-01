try:
    from backend.eduleap_app import app, init_db
except ModuleNotFoundError:
    from eduleap_app import app, init_db


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
