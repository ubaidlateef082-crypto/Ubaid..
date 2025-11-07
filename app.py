from flask import Flask, jsonify, request, send_file
from flask_cors import CORS
from models import db, Student, Subject
from service import assign_grade, sort_students, search_students
from sqlalchemy.exc import IntegrityError
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib import colors
import io

app = Flask(__name__)
CORS(app)

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///students.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)

with app.app_context():
    db.create_all()

# -------------------------------
# 1️⃣ Add or Update Student
# -------------------------------
@app.route("/api/students", methods=["POST"])
def add_student():
    data = request.json
    roll_no = data["roll_no"]
    name = data["name"]
    subjects_data = data["subjects"]

    student = Student.query.filter_by(roll_no=roll_no).first()
    if not student:
        student = Student(roll_no=roll_no, name=name)
        db.session.add(student)
        db.session.flush()

    for subj in subjects_data:
        existing = Subject.query.filter_by(student_id=student.id, name=subj["name"]).first()
        if existing:
            existing.marks = subj["marks"]  # update marks
        else:
            db.session.add(Subject(name=subj["name"], marks=subj["marks"], student_id=student.id))

    try:
        db.session.commit()
        return jsonify({"message": f"Student '{roll_no}' updated/added successfully!"}), 201
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "Duplicate subject or roll number detected!"}), 400

# -------------------------------
# 2️⃣ Get All Students
# -------------------------------
@app.route("/api/students", methods=["GET"])
def get_students():
    students = Student.query.all()
    result = []
    for s in students:
        result.append({
            "id": s.id,
            "rollNo": s.roll_no,
            "name": s.name,
            "total": sum(sub.marks for sub in s.subjects),
            "subjects": [
                {"name": sub.name, "marks": sub.marks, "grade": assign_grade(sub.marks)} 
                for sub in s.subjects
            ]
        })
    return jsonify(result)

# -------------------------------
# 3️⃣ Sorting by total marks
# -------------------------------
@app.route("/api/students/sort", methods=["GET"])
def sort_students_route():
    students = sort_students(Student.query.all())
    data = []
    for s in students:
        data.append({
            "id": s.id,
            "rollNo": s.roll_no,
            "name": s.name,
            "total": sum(sub.marks for sub in s.subjects),
            "subjects": [{"name": sub.name, "marks": sub.marks, "grade": assign_grade(sub.marks)} for sub in s.subjects]
        })
    return jsonify(data)

# -------------------------------
# 4️⃣ Search by name or roll number
# -------------------------------
@app.route("/api/students/search", methods=["GET"])
def search_students_route():
    keyword = request.args.get("q", "")
    students = Student.query.all()
    matched = search_students(students, keyword)
    data = []
    for s in matched:
        data.append({
            "id": s.id,
            "rollNo": s.roll_no,
            "name": s.name,
            "total": sum(sub.marks for sub in s.subjects),
            "subjects": [{"name": sub.name, "marks": sub.marks, "grade": assign_grade(sub.marks)} for sub in s.subjects]
        })
    return jsonify(data)

# -------------------------------
# 5️⃣ Export PDF for one student
# -------------------------------
@app.route("/api/students/pdf/<roll_no>", methods=["GET"])
def export_single_pdf(roll_no):
    s = Student.query.filter_by(roll_no=roll_no).first()
    if not s:
        return jsonify({"error": "Student not found"}), 404

    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawCentredString(300, 800, f"Report Card - {s.name}")
    pdf.setFont("Helvetica", 12)
    pdf.drawString(50, 770, f"Roll No: {s.roll_no}")
    pdf.drawString(50, 755, f"Total Marks: {sum(sub.marks for sub in s.subjects)}")

    y = 720
    pdf.drawString(50, y, "Subject")
    pdf.drawString(200, y, "Marks")
    pdf.drawString(300, y, "Grade")
    y -= 20

    for sub in s.subjects:
        pdf.drawString(50, y, sub.name)
        pdf.drawString(200, y, str(sub.marks))
        pdf.drawString(300, y, assign_grade(sub.marks))
        y -= 20

    pdf.save()
    buffer.seek(0)
    return send_file(buffer, as_attachment=True, download_name=f"{s.roll_no}_Report.pdf", mimetype="application/pdf")

# -------------------------------
# 6️⃣ Export all students as PDF
# -------------------------------
@app.route("/api/students/pdf_all", methods=["GET"])
def export_all_pdf():
    students = Student.query.all()
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawCentredString(300, 800, "All Students Report")
    y = 770
    pdf.setFont("Helvetica", 12)
    pdf.drawString(50, y, "Roll No")
    pdf.drawString(150, y, "Name")
    pdf.drawString(300, y, "Total")
    y -= 20

    for s in students:
        total = sum(sub.marks for sub in s.subjects)
        pdf.drawString(50, y, s.roll_no)
        pdf.drawString(150, y, s.name)
        pdf.drawString(300, y, str(total))
        y -= 20
        if y < 100:
            pdf.showPage()
            y = 770

    pdf.save()
    buffer.seek(0)
    return send_file(buffer, as_attachment=True, download_name="All_Students_Report.pdf", mimetype="application/pdf")

if __name__ == "__main__":
    app.run(debug=True)
