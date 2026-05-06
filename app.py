from flask import Flask, render_template, request
import matplotlib.pyplot as plt
import io, base64

app = Flask(__name__)

students = []
MAX_STUDENTS = 50
name_index = {}

grade_colors = {
    "A": "green","B+": "blue","B": "dodgerblue",
    "C+": "orange","C": "gold",
    "D+": "purple","D": "violet","F": "red"
}

# ---------- Grade ----------
def get_grade(score):
    if score >= 80: return "A"
    elif score >= 75: return "B+"
    elif score >= 70: return "B"
    elif score >= 65: return "C+"
    elif score >= 60: return "C"
    elif score >= 55: return "D+"
    elif score >= 50: return "D"
    else: return "F"

def predict_grade(score, avg):
    # ปรับคะแนนตามค่าเฉลี่ย
    if score < avg:
        predicted_score = score - 5
    else:
        predicted_score = score + 5

    # จำกัดช่วงคะแนน
    predicted_score = max(0, min(100, predicted_score))

    return get_grade(predicted_score)

# ---------- Merge Sort ----------
def merge_sort(arr):
    if len(arr) <= 1:
        return arr
    mid = len(arr)//2
    left = merge_sort(arr[:mid])
    right = merge_sort(arr[mid:])
    return merge(left, right)

def merge(left, right):
    result = []
    while left and right:
        if left[0]["score"] > right[0]["score"]:
            result.append(left.pop(0))
        else:
            result.append(right.pop(0))
    result.extend(left)
    result.extend(right)
    return result

# ---------- Average ----------
def average_score():
    if not students:
        return 0
    return sum(s["score"] for s in students) / len(students)

# ---------- Graph ----------
def create_graphs():
    if not students:
        return None, None

    grade_count = {}
    for s in students:
        g = s["grade"]
        grade_count[g] = grade_count.get(g, 0) + 1

    grades = ["A","B+","B","C+","C","D+","D","F"]
    counts = [grade_count.get(g, 0) for g in grades]
    colors = [grade_colors[g] for g in grades]

    # ----- BAR -----
    plt.figure()
    plt.bar(grades, counts, color=colors)
    plt.title("Grade Distribution (Bar)")

    img1 = io.BytesIO()
    plt.savefig(img1, format='png')
    plt.close()

    img1.seek(0)
    bar = base64.b64encode(img1.getvalue()).decode()

    # ----- PIE -----
    labels = [g for g in grades if grade_count.get(g,0) > 0]
    sizes = [grade_count[g] for g in labels]
    pie_colors = [grade_colors[g] for g in labels]

    if sizes:
        plt.figure()
        plt.pie(sizes, labels=labels, autopct='%1.1f%%', colors=pie_colors)
        plt.title("Grade Distribution (Pie)")

        img2 = io.BytesIO()
        plt.savefig(img2, format='png')
        plt.close()

        img2.seek(0)
        pie = base64.b64encode(img2.getvalue()).decode()
    else:
        pie = None

    return bar, pie

# ---------- AI ----------
def ai_analysis():
    if not students:
        return [], ([], [])

    avg = average_score()
    max_s = max(students, key=lambda x: x["score"])
    min_s = min(students, key=lambda x: x["score"])

    result = [
        f"ค่าเฉลี่ย: {avg:.2f}",
        f"คะแนนสูงสุด: {max_s['name']} ({max_s['score']})",
        f"คะแนนต่ำสุด: {min_s['name']} ({min_s['score']})"
    ]

    # 🔥 วิเคราะห์ระดับห้อง
    if avg >= 80:
        level = "ดีมาก 🔥"
    elif avg >= 70:
        level = "ดี 👍"
    elif avg >= 60:
        level = "ปานกลาง 🙂"
    else:
        level = "แย่ ⚠️"

    result.append(f"AI วิเคราะห์ว่า: ห้องนี้ผลการเรียน {level}")

    # กลุ่มเสี่ยง
    risk = [s["name"] for s in students if s["score"] < 60]
    if risk:
        result.append("กลุ่มเสี่ยง: " + ", ".join(risk))
    else:
        result.append("ไม่มีนักศึกษากลุ่มเสี่ยง")

    # 🔥 คาดการณ์เกรด
    result.append("\n📊 AI คาดการณ์แนวโน้มเกรด:")
    for s in students:
        predicted = predict_grade(s["score"], avg)
        result.append(f"- {s['name']} มีแนวโน้มได้เกรด {predicted}")

    # Ranking
    sorted_students = sorted(students, key=lambda x: x["score"], reverse=True)
    top = sorted_students[:min(3, len(students))]
    bottom = sorted_students[-min(3, len(students)):]

    return result, (top, bottom)

# ---------- Route ----------
@app.route("/", methods=["GET","POST"])
def index():
    global students

    sorted_data = students
    search_result = None
    ai_result = None
    top_bottom = None
    bar_graph = None
    pie_graph = None

    if request.method == "POST":
        action = request.form.get("action")

        # Add
        if action == "add":
            if len(students) < MAX_STUDENTS:
                name = request.form["name"]
                score = float(request.form["score"])

                student = {
                    "name": name,
                    "score": score,
                    "grade": get_grade(score)
                }

                students.append(student)

                key = name.lower()
                name_index.setdefault(key, []).append(student)

        # Sort
        elif action == "sort":
            sorted_data = merge_sort(students.copy())

        # Search
        elif action == "search":
            keyword = request.form["keyword"].lower()
            search_result = name_index.get(keyword, [])

        # AI
        elif action == "ai":
            ai_result, top_bottom = ai_analysis()

        # Graph
        elif action == "graph":
            bar_graph, pie_graph = create_graphs()

        # Delete (รายคน)
        elif action == "delete":
            name = request.form["name"]

            students[:] = [s for s in students if s["name"] != name]

            key = name.lower()
            if key in name_index:
                del name_index[key]

        # Clear All
        elif action == "clear":
            students.clear()
            name_index.clear()

    return render_template("index.html",
        students=sorted_data,
        search_result=search_result,
        ai_result=ai_result,
        top_bottom=top_bottom,
        bar_graph=bar_graph,
        pie_graph=pie_graph
    )

# ---------- Run ----------
if __name__ == "__main__":
    app.run(debug=True)