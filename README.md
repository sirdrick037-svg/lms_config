# SkillNest – Learning Management System API

SkillNest is the backend API for a Learning Management System (LMS) built using Python, Django and Django REST Framework.

The application provides APIs for managing users, courses, lessons, student enrolments, learning progress, quizzes, assessments and payment-related functionality.

It is designed to work with a React frontend and supports three main user roles:

- **Students:** Browse courses, enrol in courses, access lessons, track learning progress and take quizzes.
- **Instructors:** Manage assigned courses, create lessons and quizzes, and review student quiz submissions.
- **Administrators:** Oversee users, instructors, courses and platform activities.

## Live Applications

- **Frontend:** https://lms-config-psi.vercel.app/
- **Backend API:** https://lms-config.onrender.com/
- **API Documentation:** https://lms-config.onrender.com/api/docs/

## Features

### Authentication and User Management
- User registration and authentication.
- Role-based access control.
- Student, instructor and administrator roles.

### Course and Lesson Management
- Create, retrieve and manage courses.
- Assign multiple instructors to courses.
- Manage course publication status.
- Create and manage course lessons.
- Retrieve lessons belonging to specific courses.

### Enrolment and Learning Progress
- Student course enrolment.
- Enrolment management.
- Track lesson completion.
- Record student learning progress.

### Quizzes and Assessments
- Create and publish quizzes.
- Add multiple-choice questions with four answer options.
- Start and submit quiz attempts.
- Automatically calculate quiz scores.
- Track quiz attempts and results.

### Instructor Quiz Review
- Students select an instructor assigned to the course when submitting a quiz.
- Quiz submissions are assigned to the selected instructor.
- Only the selected instructor or an administrator can review the submission.
- Instructors can approve or reject submissions.
- Review status, reviewer information and timestamps are recorded.
- Students can view their review status and results.

### Payment Functionality
- Payment-related functionality connected to course enrolment.
- Demo payment mode for testing without initiating a real transaction.
- M-Pesa integration is a planned improvement for production payments.

## Technologies Used

- Python
- Django
- Django REST Framework
- Django REST Framework Simple JWT
- drf-spectacular
- SQLite during development
- PostgreSQL for production
- Postman
- Git and GitHub

## Project Structure

```text
lms_config/
├── manage.py
├── lms_config/
│   ├── settings.py
│   └── urls.py
├── accounts/
├── courses/
├── enrollments/
├── assessments/
├── contact/
└── README.md
```

## Getting Started

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd YOUR_PROJECT_FOLDER
```

Replace the placeholders with your repository URL and project folder name.

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

On macOS or Linux:

```bash
source venv/bin/activate
```

### 3. Install dependencies

If a `requirements.txt` file is available:

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file if required by your project configuration.

Configure the necessary Django settings, including:

- Secret key
- Debug mode
- Allowed hosts
- Database configuration
- Frontend URL
- Payment settings, where applicable

Never commit your `.env` file or expose sensitive credentials.

### 5. Apply database migrations

```bash
python manage.py migrate
```

If model changes require new migrations:

```bash
python manage.py makemigrations
python manage.py migrate
```

### 6. Create an administrator account

```bash
python manage.py createsuperuser
```

Follow the prompts to create an administrator account.

### 7. Start the development server

```bash
python manage.py runserver
```

The API will be available at:

```text
http://127.0.0.1:8000/
```

## API Endpoints

Some of the main API routes include:

| Method | Endpoint | Purpose |
|---|---|---|
| GET, POST | `/api/courses/` | List and create courses |
| GET, PUT, PATCH, DELETE | `/api/courses/{id}/` | Retrieve and manage courses |
| GET, POST | `/api/courses/lessons/` | List and create lessons |
| GET, POST | `/api/enrollments/` | Manage student enrolments |
| GET, POST | `/api/enrollments/progress/` | Manage lesson progress |
| GET, POST | `/api/assessments/quizzes/` | Manage quizzes |
| GET, POST | `/api/assessments/attempts/` | View attempts or start a quiz |
| POST | `/api/assessments/attempts/{attempt_id}/submit/` | Submit quiz answers |
| GET | `/api/docs/` | Swagger API documentation |

Authentication endpoints are available under `/api/auth/`.

Additional assessment review and payment endpoints are available according to the configured URL routes.

Available HTTP methods and permissions depend on the individual views.

## Quiz Submission and Review Workflow

SkillNest includes an instructor-based quiz review process:

1. A student starts a published quiz.
2. The student answers the quiz questions.
3. Before submitting, the student selects an instructor assigned to the course.
4. The backend validates the selected instructor.
5. The quiz is submitted and automatically graded.
6. The submission receives a pending review status.
7. The selected instructor reviews and approves or rejects the submission.
8. The student can view the review status and results.

## Example API Requests

### Create a Quiz

**POST** `/api/assessments/quizzes/`

```json
{
  "course": 10,
  "title": "Cybersecurity Fundamentals Quiz",
  "description": "Test your understanding of cybersecurity fundamentals.",
  "passing_score": 50,
  "is_published": true
}
```

The course must exist, and the authenticated user must have permission to create quizzes for it.

### Create a Multiple-Choice Question

**POST** `/api/assessments/quizzes/7/questions/`

```json
{
  "text": "What is the main purpose of a firewall?",
  "option_a": "To edit documents",
  "option_b": "To filter network traffic",
  "option_c": "To play media",
  "option_d": "To create passwords",
  "correct_answer": "B"
}
```

### Start a Quiz Attempt

**POST** `/api/assessments/attempts/`

```json
{
  "quiz": 7
}
```

The student must meet the applicable quiz access requirements.

### Submit Quiz Answers

**POST** `/api/assessments/attempts/2/submit/`

```json
{
  "selected_reviewer": 3,
  "answers": [
    {
      "question": 8,
      "selected_answer": "B"
    },
    {
      "question": 9,
      "selected_answer": "A"
    }
  ]
}
```

The selected reviewer must be an instructor assigned to the quiz's course.

The backend validates the answers, calculates the score and saves the submission for instructor review.

## Authentication

Protected API endpoints require authentication.

If JWT authentication is enabled:

1. Authenticate through the configured login endpoint.
2. Obtain an access token.
3. Open the Authorization tab in Postman.
4. Select Bearer Token.
5. Enter the access token.
6. Send the request.

Never commit passwords, access tokens or secret keys to GitHub.

## API Documentation

Start the Django development server and visit:

- **Swagger UI:** `http://127.0.0.1:8000/api/docs/`
- **ReDoc:** `http://127.0.0.1:8000/api/redoc/`

These interfaces provide interactive documentation for the available API endpoints.

## Testing

The API can be tested using Postman and Swagger.

Recommended test scenarios include:

- User registration and authentication.
- Role-based permissions.
- Course creation and management.
- Instructor assignment.
- Student enrolment.
- Lesson completion and progress tracking.
- Quiz creation and question management.
- Quiz submission and automatic grading.
- Instructor selection and quiz review.
- Quiz approval and rejection.
- Payment functionality using demo mode.

## Future Improvements

- Complete production M-Pesa payment integration.
- Add pagination, filtering and search.
- Improve student performance analytics.
- Expand automated unit and integration tests.
- Improve payment transaction handling.
- Add notifications for quiz reviews and payments.

## Author

Developed as part of the SkillNest Learning Management System project.