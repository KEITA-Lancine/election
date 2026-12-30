import os
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session, abort
from werkzeug.security import check_password_hash
import pymysql
from pymysql.cursors import DictCursor

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-before-deploying")

def db():
    return pymysql.connect(
        host=os.environ["DB_HOST"],
        port=int(os.environ.get("DB_PORT", "3306")),
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        database=os.environ["DB_NAME"],
        charset="utf8mb4",
        cursorclass=DictCursor,
        autocommit=False
    )

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("admin_logged_in"):
            return redirect(url_for("login", next=request.path))
        return fn(*args, **kwargs)
    return wrapper

# Tables and columns are explicitly allow-listed to prevent SQL injection.
CONFIG = {
    "electeurs": {
        "title": "Électeurs", "pk": "id_electeur",
        "columns": [
            ("numero_carte", "Numéro de carte", "text", True),
            ("nom", "Nom", "text", True),
            ("prenom", "Prénom", "text", True),
            ("date_naissance", "Date de naissance", "date", True),
            ("sexe", "Sexe", "select", True, [("M", "Masculin"), ("F", "Féminin")]),
            ("adresse", "Adresse", "text", True),
        ],
        "list": ["id_electeur", "numero_carte", "nom", "prenom", "date_naissance", "sexe", "adresse"]
    },
    "partis": {
        "title": "Partis politiques", "pk": "id_parti",
        "columns": [
            ("nom_parti", "Nom du parti", "text", True),
            ("sigle", "Sigle", "text", True),
            ("description", "Description", "textarea", False),
        ],
        "list": ["id_parti", "nom_parti", "sigle", "description"]
    },
    "elections": {
        "title": "Élections", "pk": "id_election",
        "columns": [
            ("nom_election", "Nom de l'élection", "text", True),
            ("type_election", "Type d'élection", "text", True),
            ("date_debut", "Date et heure de début", "datetime-local", True),
            ("date_fin", "Date et heure de fin", "datetime-local", True),
            ("statut", "Statut", "select", True, [
                ("PREVUE", "Prévue"), ("EN_COURS", "En cours"),
                ("TERMINEE", "Terminée"), ("ANNULEE", "Annulée")]),
        ],
        "list": ["id_election", "nom_election", "type_election", "date_debut", "date_fin", "statut"]
    },
    "bureaux_vote": {
        "title": "Bureaux de vote", "pk": "id_bureau",
        "columns": [
            ("id_election", "Élection", "fk", True, "elections", "id_election", "nom_election"),
            ("code_bureau", "Code du bureau", "text", True),
            ("region", "Région", "text", True),
            ("prefecture", "Préfecture", "text", True),
            ("localite", "Localité", "text", True),
        ],
        "list": ["id_bureau", "id_election", "code_bureau", "region", "prefecture", "localite"]
    },
    "candidats": {
        "title": "Candidats", "pk": "id_candidat",
        "columns": [
            ("id_election", "Élection", "fk", True, "elections", "id_election", "nom_election"),
            ("id_parti", "Parti politique (facultatif)", "fk_optional", False, "partis", "id_parti", "nom_parti"),
            ("nom", "Nom", "text", True),
            ("prenom", "Prénom", "text", True),
            ("slogan", "Slogan", "text", False),
        ],
        "list": ["id_candidat", "id_election", "id_parti", "nom", "prenom", "slogan"]
    },
    "inscriptions": {
        "title": "Inscriptions électorales", "pk": "id_inscription",
        "columns": [
            ("id_electeur", "Électeur", "fk", True, "electeurs", "id_electeur", "numero_carte"),
            ("id_election", "Élection", "fk", True, "elections", "id_election", "nom_election"),
            ("id_bureau", "Bureau de vote", "fk", True, "bureaux_vote", "id_bureau", "code_bureau"),
        ],
        "list": ["id_inscription", "id_electeur", "id_election", "id_bureau", "date_inscription"]
    },
    "votes": {
        "title": "Votes enregistrés", "pk": "id_vote",
        "columns": [
            ("id_inscription", "Inscription", "fk", True, "inscriptions", "id_inscription", "id_inscription"),
            ("id_election", "Élection", "fk", True, "elections", "id_election", "nom_election"),
            ("id_candidat", "Candidat", "fk", True, "candidats", "id_candidat", "nom"),
        ],
        "list": ["id_vote", "id_inscription", "id_election", "id_candidat", "date_vote"]
    },
}

def get_options(conn, table, pk, label):
    with conn.cursor() as cur:
        cur.execute(f"SELECT `{pk}` AS id, `{label}` AS label FROM `{table}` ORDER BY `{label}`")
        return cur.fetchall()

def form_fields(conn, cfg):
    fields = []
    for col in cfg["columns"]:
        name, label, kind, required = col[:4]
        field = {"name": name, "label": label, "kind": kind, "required": required, "options": []}
        if kind == "select":
            field["options"] = [{"id": v, "label": lab} for v, lab in col[4]]
        elif kind in ("fk", "fk_optional"):
            field["options"] = get_options(conn, col[4], col[5], col[6])
        fields.append(field)
    return fields

def list_rows(conn, table, cfg):
    cols = ", ".join(f"`{c}`" for c in cfg["list"])
    with conn.cursor() as cur:
        cur.execute(f"SELECT {cols} FROM `{table}` ORDER BY `{cfg['pk']}` DESC LIMIT 500")
        return cur.fetchall()

@app.route("/")
def home():
    if not session.get("admin_logged_in"):
        return redirect(url_for("login"))
    return redirect(url_for("dashboard"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = os.environ.get("ADMIN_USERNAME", "admin")
        password_hash = os.environ.get("ADMIN_PASSWORD_HASH")
        entered_user = request.form.get("username", "")
        entered_password = request.form.get("password", "")
        if not password_hash:
            flash("La variable ADMIN_PASSWORD_HASH n'est pas configurée sur le serveur.", "danger")
        elif entered_user == username and check_password_hash(password_hash, entered_password):
            session["admin_logged_in"] = True
            return redirect(request.args.get("next") or url_for("dashboard"))
        else:
            flash("Identifiants incorrects.", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/dashboard")
@login_required
def dashboard():
    conn = db()
    try:
        counts = {}
        with conn.cursor() as cur:
            for table, label in [
                ("electeurs", "Électeurs"), ("partis", "Partis"),
                ("candidats", "Candidats"), ("elections", "Élections"),
                ("bureaux_vote", "Bureaux"), ("votes", "Votes")
            ]:
                cur.execute(f"SELECT COUNT(*) AS n FROM `{table}`")
                counts[label] = cur.fetchone()["n"]
            cur.execute("""
                SELECT id_election, nom_election, statut, date_debut, date_fin
                FROM elections ORDER BY id_election DESC LIMIT 5
            """)
            recent = cur.fetchall()
        return render_template("dashboard.html", counts=counts, recent=recent)
    finally:
        conn.close()

@app.route("/<table>")
@login_required
def table_list(table):
    if table not in CONFIG:
        abort(404)
    conn = db()
    try:
        cfg = CONFIG[table]
        rows = list_rows(conn, table, cfg)
        return render_template("table_list.html", table=table, cfg=cfg, rows=rows)
    finally:
        conn.close()

@app.route("/<table>/add", methods=["GET", "POST"])
@login_required
def add_record(table):
    if table not in CONFIG:
        abort(404)
    cfg = CONFIG[table]
    conn = db()
    try:
        fields = form_fields(conn, cfg)
        if request.method == "POST":
            names, values = [], []
            for f in fields:
                value = request.form.get(f["name"], "").strip()
                if f["kind"] == "datetime-local" and value:
                    value = value.replace("T", " ") + (":00" if len(value) == 16 else "")
                if f["required"] and not value:
                    flash(f"Le champ « {f['label']} » est obligatoire.", "danger")
                    return render_template("record_form.html", table=table, cfg=cfg, fields=fields, row={})
                names.append(f["name"])
                values.append(value or None)
            placeholders = ", ".join(["%s"] * len(names))
            columns = ", ".join(f"`{n}`" for n in names)
            with conn.cursor() as cur:
                cur.execute(f"INSERT INTO `{table}` ({columns}) VALUES ({placeholders})", values)
            conn.commit()
            flash("Enregistrement ajouté avec succès.", "success")
            return redirect(url_for("table_list", table=table))
        return render_template("record_form.html", table=table, cfg=cfg, fields=fields, row={})
    except Exception as e:
        conn.rollback()
        flash(f"Impossible d'enregistrer : {e}", "danger")
        return render_template("record_form.html", table=table, cfg=cfg, fields=form_fields(conn, cfg), row={})
    finally:
        conn.close()

@app.route("/<table>/edit/<int:record_id>", methods=["GET", "POST"])
@login_required
def edit_record(table, record_id):
    if table not in CONFIG:
        abort(404)
    cfg = CONFIG[table]
    conn = db()
    try:
        with conn.cursor() as cur:
            cur.execute(f"SELECT * FROM `{table}` WHERE `{cfg['pk']}`=%s", (record_id,))
            row = cur.fetchone()
        if not row:
            abort(404)
        fields = form_fields(conn, cfg)
        if request.method == "POST":
            assignments, values = [], []
            for f in fields:
                value = request.form.get(f["name"], "").strip()
                if f["kind"] == "datetime-local" and value:
                    value = value.replace("T", " ") + (":00" if len(value) == 16 else "")
                if f["required"] and not value:
                    flash(f"Le champ « {f['label']} » est obligatoire.", "danger")
                    return render_template("record_form.html", table=table, cfg=cfg, fields=fields, row=row, editing=True)
                assignments.append(f"`{f['name']}`=%s")
                values.append(value or None)
            values.append(record_id)
            with conn.cursor() as cur:
                cur.execute(f"UPDATE `{table}` SET {', '.join(assignments)} WHERE `{cfg['pk']}`=%s", values)
            conn.commit()
            flash("Enregistrement modifié avec succès.", "success")
            return redirect(url_for("table_list", table=table))
        return render_template("record_form.html", table=table, cfg=cfg, fields=fields, row=row, editing=True)
    except Exception as e:
        conn.rollback()
        flash(f"Impossible de modifier : {e}", "danger")
        return redirect(url_for("table_list", table=table))
    finally:
        conn.close()

@app.route("/<table>/delete/<int:record_id>", methods=["POST"])
@login_required
def delete_record(table, record_id):
    if table not in CONFIG:
        abort(404)
    cfg = CONFIG[table]
    conn = db()
    try:
        with conn.cursor() as cur:
            cur.execute(f"DELETE FROM `{table}` WHERE `{cfg['pk']}`=%s", (record_id,))
        conn.commit()
        flash("Enregistrement supprimé.", "success")
    except Exception as e:
        conn.rollback()
        flash(f"Suppression impossible : cet enregistrement est peut-être utilisé dans une autre table. Détail : {e}", "danger")
    finally:
        conn.close()
    return redirect(url_for("table_list", table=table))

@app.route("/resultats")
@login_required
def results():
    conn = db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM resultats ORDER BY id_election, nombre_voix DESC")
            rows = cur.fetchall()
        return render_template("results.html", rows=rows)
    finally:
        conn.close()

@app.errorhandler(500)
def server_error(error):
    return render_template("error.html", message="Une erreur interne est survenue. Vérifie la configuration de la base de données et les journaux Render."), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
