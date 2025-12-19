from flask import Flask, request, jsonify
import mysql.connector
app = Flask(__name__)

# ---------- Database Connection ----------
def get_db_connection():
    return mysql.connector.connect(
        host="database-2.cv8o8mcw2tfs.ap-south-1.rds.amazonaws.com",
        user="admin",         # change if needed
        password="24wh5a0501", # change if needed
        database="aws"
    )

# ---------- Test Endpoint ----------
@app.get("/info")
def get_info():
    return jsonify({"message": "Nutrition API is running!"}), 200


# ---------- Get All Nutrition Records ----------
@app.get("/allNutrition")
def get_all_nutrition():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)  # ✅ dictionary=True gives dict directly
        cursor.execute("SELECT * FROM nutrition;")
        results = cursor.fetchall()
        cursor.close()
        conn.close()
        return jsonify(results), 200
    except Exception as e:
        print("Database error:", e)
        return jsonify({"error": str(e)}), 500


# ---------- Get Nutrition by Name ----------
@app.get("/nutrition")
def get_nutrition():
    food_name = request.args.get('name')
    if not food_name:
        return jsonify({"error": "Missing 'name' query parameter"}), 400
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM nutrition WHERE LOWER(name)=LOWER(%s);", (food_name,))
        results = cursor.fetchall()
        cursor.close()
        conn.close()
        if not results:
            return jsonify({"message": f"No nutrition info found for '{food_name}'"}), 404
        return jsonify(results), 200
    except Exception as e:
        print("Database error:", e)
        return jsonify({"error": str(e)}), 500


# ---------- Add a Nutrition Record ----------
@app.post("/addNutrition")
def add_nutrition():
    if not request.is_json:
        return jsonify({"error": "Request must be JSON"}), 415
    data = request.get_json()

    required_keys = ["name", "serving_size", "calories", "protein", "fat", "carbohydrate"]
    missing_keys = [key for key in required_keys if key not in data]
    if missing_keys:
        return jsonify({"error": f"Missing required fields: {', '.join(missing_keys)}"}), 400

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO nutrition (name, serving_size, calories, protein, fat, carbohydrate) VALUES (%s,%s,%s,%s,%s,%s)",
            (data["name"], data["serving_size"], data["calories"], data["protein"], data["fat"], data["carbohydrate"])
        )
        conn.commit()
        new_id = cursor.lastrowid
        cursor.close()
        conn.close()
        return jsonify({"message": "Record inserted successfully", "id": new_id, "data": data}), 201
    except Exception as e:
        print("Insert error:", e)
        return jsonify({"error": str(e)}), 500


# ---------- Update Nutrition Record Conditionally ----------
@app.put("/updateNutritionConditional/<int:id>")
def update_nutrition_conditional(id):
    if not request.is_json:
        return jsonify({"error": "Request must be JSON"}), 415
    data = request.get_json()
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Condition: update only if calories > 50
        cursor.execute("SELECT calories FROM nutrition WHERE id=%s;", (id,))
        result = cursor.fetchone()
        if not result:
            cursor.close()
            conn.close()
            return jsonify({"error": "Record not found"}), 404

        if result["calories"] <= 50:
            cursor.close()
            conn.close()
            return jsonify({"message": "Record not updated because calories <= 50"}), 200

        # Update allowed fields
        update_keys = ["name", "serving_size", "calories", "protein", "fat", "carbohydrate"]
        fields_to_update = {key: data[key] for key in update_keys if key in data}
        if not fields_to_update:
            cursor.close()
            conn.close()
            return jsonify({"error": "No valid fields to update provided"}), 400

        set_clause = ", ".join(f"{key}=%s" for key in fields_to_update.keys())
        values = list(fields_to_update.values()) + [id]
        cursor.execute(f"UPDATE nutrition SET {set_clause} WHERE id=%s;", tuple(values))
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({"message": "Record updated successfully", "updated_fields": fields_to_update}), 200
    except Exception as e:
        print("Conditional update error:", e)
        return jsonify({"error": str(e)}), 500


# ---------- Delete Nutrition Record Conditionally ----------
# ---------- Delete Nutrition Record Conditionally ----------
@app.delete("/deleteNutritionConditional/<int:id>")
def delete_nutrition_conditional(id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Condition: delete only if protein < 1
        cursor.execute("SELECT protein FROM nutrition WHERE id=%s;", (id,))
        result = cursor.fetchone()
        if not result:
            cursor.close()
            conn.close()
            return jsonify({"error": "Record not found"}), 404

        # ✅ Convert to float before comparing
        current_protein = float(result["protein"])
        if current_protein >= 1:
            cursor.close()
            conn.close()
            return jsonify({"message": "Record not deleted because protein >= 1"}), 200

        # Delete record
        cursor.execute("DELETE FROM nutrition WHERE id=%s;", (id,))
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({"message": "Record deleted successfully"}), 200
    except Exception as e:
        print("Conditional delete error:", e)
        return jsonify({"error": str(e)}), 500

# ---------- Run Flask App ----------
if __name__ == "__main__":
    app.run(debug=True, port=5000)
