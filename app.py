from flask import Flask, render_template, request, redirect, url_for, session
import psycopg2
from psycopg2.extras import RealDictCursor
from datetime import date

app = Flask(__name__)
app.secret_key = "kitchen_secret_2026"
DB = {"dbname": "kitchen_db", "user": "sabinazumabaeva", "password": "", "host": "localhost", "port": "5432"}

def db():
    return psycopg2.connect(**DB, cursor_factory=RealDictCursor)

@app.route("/", methods=["GET", "POST"])
def index():
    c = db(); cur = c.cursor()
    error = None

    if request.method == "POST":
        act = request.form.get("action")
        if act == "login_user":
            if request.form.get("password") == "1234":
                session["role"] = "user"
                session["user_id"] = int(request.form["user_id"])
                session["fridge"] = {}
            else:
                error = "Неверный пароль пользователя (введите: 1234)"
        elif act == "register_user":
            cur.execute('SELECT COALESCE(MAX("id_Пользователя"), 0) + 1 AS id FROM public."Пользователь";')
            nid = cur.fetchone()["id"]
            cur.execute('INSERT INTO public."Пользователь" ("id_Пользователя", "name", "email", "Дата_регистрации") VALUES (%s, %s, %s, %s);',
                        (nid, request.form["name"], request.form["email"], date.today()))
            c.commit()
            session["role"] = "user"
            session["user_id"] = nid
            session["fridge"] = {}
        elif act == "login_admin":
            if request.form.get("admin_password") == "admin":
                session["role"] = "admin"
                return redirect(url_for("admin"))
            else:
                error = "Неверный пароль администратора (введите: admin)"
        elif act == "logout":
            session.clear()
        elif act == "add_fridge":
            f = session.get("fridge", {})
            f[request.form["ing_name"].strip().lower()] = float(request.form["amount"])
            session["fridge"] = f
        elif act == "clear_fridge":
            session["fridge"] = {}
        elif act == "fav" and session.get("user_id"):
            uid, rid = session["user_id"], int(request.form["recipe_id"])
            cur.execute('SELECT 1 FROM public."Избранное" WHERE "id_Пользователя"=%s AND "id_Рецепта"=%s;', (uid, rid))
            if cur.fetchone():
                cur.execute('DELETE FROM public."Избранное" WHERE "id_Пользователя"=%s AND "id_Рецепта"=%s;', (uid, rid))
            else:
                cur.execute('INSERT INTO public."Избранное" ("id_Пользователя", "id_Рецепта", "Дата_добавления") VALUES (%s, %s, %s);', (uid, rid, date.today()))
            c.commit()
        if not error:
            return redirect(url_for("index"))

    cur.execute('SELECT * FROM public."Пользователь" ORDER BY "id_Пользователя" LIMIT 30;')
    users = cur.fetchall()
    cur.execute('SELECT * FROM public."Категории" ORDER BY "id_Категории";')
    cats = cur.fetchall()

    current_user = None
    favs = []
    recipes = []
    fridge = session.get("fridge", {})

    if session.get("role") == "user":
        cur.execute('SELECT * FROM public."Пользователь" WHERE "id_Пользователя"=%s;', (session["user_id"],))
        current_user = cur.fetchone()
        cur.execute('SELECT "id_Рецепта" FROM public."Избранное" WHERE "id_Пользователя"=%s;', (session["user_id"],))
        favs = [x["id_Рецепта"] for x in cur.fetchall()]

        cur.execute('SELECT r.*, c."Название" AS cat_name FROM public."Рецепт" r LEFT JOIN public."Категории" c ON r."id_Категории"=c."id_Категории" ORDER BY r."id_Рецепта" DESC;')
        all_rec = cur.fetchall()
        cat_f, diff_f, fav_f = request.args.get("cat", ""), request.args.get("diff", ""), request.args.get("fav", "")

        for r in all_rec:
            cur.execute('SELECT sr."Количество", i."Название", i."Единица_измерения" FROM public."Состав_рецепта" sr JOIN public."Ингредиент" i ON sr."id_Ингредиента"=i."id_Ингредиента" WHERE sr."id_Рецепта"=%s;', (r["id_Рецепта"],))
            r["ings"] = cur.fetchall()
            if cat_f and str(r["id_Категории"]) != cat_f: continue
            if diff_f and r["Сложность"] != diff_f: continue
            if fav_f and r["id_Рецепта"] not in favs: continue
            if fridge:
                if not r["ings"]: continue
                def has_ing(ing):
                    iname = ing["Название"].lower()
                    return any((k in iname or iname in k) and amt >= ing["Количество"] for k, amt in fridge.items())
                if request.args.get("strict") == "1":
                    if not all(has_ing(i) for i in r["ings"]): continue
                else:
                    if not any(has_ing(i) for i in r["ings"]): continue
            recipes.append(r)

    cur.close(); c.close()
    return render_template("index.html", role=session.get("role"), users=users, current_user=current_user, cats=cats, recipes=recipes, favs=favs, fridge=fridge, error=error)

@app.route("/admin", methods=["GET", "POST"])
def admin():
    if session.get("role") != "admin":
        return redirect(url_for("index"))
    c = db(); cur = c.cursor()
    if request.method == "POST":
        act = request.form.get("action")
        if act == "add_cat":
            cur.execute('SELECT COALESCE(MAX("id_Категории"), 0) + 1 AS id FROM public."Категории";')
            cur.execute('INSERT INTO public."Категории" ("id_Категории", "Название", "Описание") VALUES (%s, %s, %s);', (cur.fetchone()["id"], request.form["name"], ""))
        elif act == "del_cat":
            cur.execute('DELETE FROM public."Категории" WHERE "id_Категории"=%s;', (int(request.form["id"]),))
        elif act == "add_rec":
            cur.execute('SELECT COALESCE(MAX("id_Рецепта"), 0) + 1 AS id FROM public."Рецепт";')
            rid = cur.fetchone()["id"]
            cur.execute('INSERT INTO public."Рецепт" ("id_Рецепта", "Название", "Сложность", "Кол_во_порций", "Инструкция", "id_Категории") VALUES (%s, %s, %s, %s, %s, %s);',
                        (rid, request.form["name"], request.form["diff"], int(request.form["portions"]), request.form["inst"], int(request.form["cat_id"])))
            for line in request.form["ings_text"].splitlines():
                if "-" in line:
                    iname, amt = [x.strip() for x in line.split("-", 1)]
                    cur.execute('SELECT "id_Ингредиента" FROM public."Ингредиент" WHERE LOWER("Название")=LOWER(%s);', (iname,))
                    row = cur.fetchone()
                    if row: iid = row["id_Ингредиента"]
                    else:
                        cur.execute('SELECT COALESCE(MAX("id_Ингредиента"), 0) + 1 AS id FROM public."Ингредиент";')
                        iid = cur.fetchone()["id"]
                        cur.execute('INSERT INTO public."Ингредиент" ("id_Ингредиента", "Название", "Единица_измерения") VALUES (%s, %s, %s);', (iid, iname.capitalize(), "г"))
                    cur.execute('INSERT INTO public."Состав_рецепта" ("id_Рецепта", "id_Ингредиента", "Количество") VALUES (%s, %s, %s);', (rid, iid, float(amt)))
        elif act == "del_rec":
            rid = int(request.form["id"])
            cur.execute('DELETE FROM public."Состав_рецепта" WHERE "id_Рецепта"=%s;', (rid,))
            cur.execute('DELETE FROM public."Избранное" WHERE "id_Рецепта"=%s;', (rid,))
            cur.execute('DELETE FROM public."Рецепт" WHERE "id_Рецепта"=%s;', (rid,))
        c.commit()
        return redirect(url_for("admin"))

    cur.execute('SELECT * FROM public."Категории" ORDER BY "id_Категории";')
    cats = cur.fetchall()
    cur.execute('SELECT r.*, c."Название" AS cat_name FROM public."Рецепт" r LEFT JOIN public."Категории" c ON r."id_Категории"=c."id_Категории" ORDER BY r."id_Рецепта" DESC;')
    recipes = cur.fetchall()
    cur.close(); c.close()
    return render_template("admin.html", cats=cats, recipes=recipes)

if __name__ == "__main__":
    app.run(port=8000, debug=True)
