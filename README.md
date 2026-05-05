# AI Enquiry Assistant

AI Enquiry Assistant is a Flask-based chatbot web application for handling student course enquiries. It helps students ask about Python and Data Science courses, collects lead details, stores them in SQLite, and displays all enquiries in an admin dashboard.

## Features

- Chatbot interface for student enquiries
- Answers questions about course fees, duration, placements, batches, and course details
- Collects student name, interested course, and phone number
- Handles simple spelling mistakes and short forms like `py`, `pyton`, and `ds`
- Validates Indian 10-digit mobile numbers
- Saves enquiries in a SQLite database
- Admin dashboard to view captured leads

## Technologies Used

- Python
- Flask
- HTML
- CSS
- JavaScript
- SQLite
- Git and GitHub

## Project Structure

```text
AI-Enquiry-Assistant/
├── app.py
├── leads.db
├── templates/
│   ├── index.html
│   └── admin.html
├── static/
│   └── style.css
├── AI_Enquiry_Assistant_Workflow.pptx
├── AI_Enquiry_Assistant_Workflow.pdf
├── .gitignore
└── README.md
```

## How to Run

1. Clone the repository:

```bash
git clone https://github.com/anjana-43/AI-Enquiry-Assistant.git
```

2. Open the project folder:

```bash
cd AI-Enquiry-Assistant
```

3. Install Flask:

```bash
pip install flask
```

4. Run the application:

```bash
python app.py
```

5. Open the chat page in your browser:

```text
http://127.0.0.1:5000
```

6. Open the admin dashboard:

```text
http://127.0.0.1:5000/admin
```

## How It Works

The student uses the chat page to ask course-related questions. The frontend sends each message to the Flask backend using JavaScript `fetch`.

The backend checks the message, detects the user's intent, and replies with the correct information. It also collects the student's name, course interest, and phone number step by step.

Once the required details are available, the enquiry is saved in the SQLite database. The admin dashboard reads the saved records and shows them in a table for follow-up.

## Example Conversation

```text
Student: Hi
Bot: Welcome to ABC Institute! May I know your name?

Student: My name is Anjana
Bot: Thanks, Anjana. Which course are you interested in: Python or Data Science?

Student: Python
Bot: Thanks, Anjana. Please share your phone number so our counsellor can contact you.

Student: 9876543210
Bot: Thank you, Anjana. Your phone number has been saved.

Student: What are the fees?
Bot: The fees for Python is Rs. 15,000.
```

## Use Case

This solution can be used by training institutes, coaching centers, colleges, and online course providers to answer repeated student enquiries and collect admission leads automatically.

## Future Improvements

- Add real AI/NLP model integration
- Add admin login authentication
- Add CSV or Excel export for leads
- Add email or WhatsApp notifications
- Add more courses through an admin panel
- Deploy the application online

## Repository

```text
https://github.com/anjana-43/AI-Enquiry-Assistant
```
