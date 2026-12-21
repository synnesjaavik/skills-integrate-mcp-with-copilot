# Mergington High School Activities API

A super simple FastAPI application that allows students to view and sign up for extracurricular activities.

## Features

- View all available extracurricular activities
- Teachers can sign in to register or unregister students

## Getting Started

1. Install the dependencies:

   ```
   pip install -r requirements.txt
   ```

2. Create a teacher account. The command prompts for the assigned password without
   putting it in the command history:

   ```
   python src/manage_teachers.py TEACHER_USERNAME
   ```

   Password hashes are saved in `src/teachers.json`, which is ignored by Git.
   Never commit or share this file. Run the command again to add a teacher or
   change a password. Set `TEACHER_CREDENTIALS_FILE` to use a different file;
   keep it outside the static directory and out of version control.

3. Run the application from the repository root:

   ```
   uvicorn src.app:app --reload
   ```

4. Open your browser and go to:
   - Application: http://localhost:8000/
   - API documentation: http://localhost:8000/docs
   - Alternative documentation: http://localhost:8000/redoc

Use the account icon to log in. Only logged-in teachers can register or remove
students; everyone can view the activity and participant lists. Teacher sessions
expire after eight hours and are lost when the server restarts. Run one server
worker, since sessions are stored in memory. Use HTTPS when deploying so
passwords and session tokens are protected in transit.

To run the tests, install `requirements-dev.txt` and run
`python -m unittest discover -s tests`.

## API Endpoints

| Method | Endpoint                                                          | Description                                                         |
| ------ | ----------------------------------------------------------------- | ------------------------------------------------------------------- |
| GET    | `/activities`                                                     | Get all activities with their details and current participant count |
| POST   | `/auth/login`                                                     | Exchange teacher credentials for a session token                   |
| GET    | `/auth/me`                                                        | Check the current teacher session                                  |
| POST   | `/auth/logout`                                                    | Revoke the current teacher session                                 |
| POST   | `/activities/{activity_name}/signup?email=student@mergington.edu` | Register a student (teacher only)                                  |
| DELETE | `/activities/{activity_name}/unregister?email=student@mergington.edu` | Unregister a student (teacher only)                             |

Send the login token as an `Authorization: Bearer <token>` header for protected
endpoints.

## Data Model

The application uses a simple data model with meaningful identifiers:

1. **Activities** - Uses activity name as identifier:

   - Description
   - Schedule
   - Maximum number of participants allowed
   - List of student emails who are signed up

2. **Students** - Identified by email in each activity's participant list.

All data is stored in memory, which means data will be reset when the server restarts.
