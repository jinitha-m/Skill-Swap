🎓 SkillSwap – AI-Powered Peer-to-Peer Learning Platform

🤝 Empowering students to teach, learn, and grow together — powered by AI matchmaking and campus collaboration.

📖 Overview

SkillSwap is an innovative, AI-driven platform that enables students to exchange skills within their campus.
Each student can list what they can teach and what they want to learn, and the system intelligently matches them with the best peers for mutual learning.

The platform aims to foster a self-sustaining learning ecosystem — where knowledge, mentorship, and growth happen collaboratively.

🌟 Core Features

User Authentication (Campus Login) – Students sign up using verified college email IDs.

Skill Profiles – Each user lists skills they can teach and want to learn.

AI-Based Skill Matching – ML model suggests best peer matches based on skill similarity and interest overlap.

Smart Recommendations – Personalized mentor/learner suggestions based on profile history and ratings.

Session Booking System – Users can schedule 1:1 or group learning sessions (online/offline).

Chat / Messaging – In-app chat or quick message option to coordinate sessions.

Gamification & Rewards – Earn badges, points, and ranks for teaching or learning.

Rating & Feedback System – Both teacher and learner rate each session for credibility.

Skill Verification – Admin or peer endorsements validate skill authenticity.

Skill Challenges / Events – Weekly skill contests (e.g., “Python Week” or “Design Sprint”).

Dashboard & Analytics – Displays stats like hours taught, sessions attended, and skill progress.

Community Feed – Share achievements, skill milestones, or upcoming sessions.

## Frontend (React) — Development setup

This project includes a small React app located in `frontend/`. During development it's easiest to run the React dev server and the Django dev server concurrently.

1. Install frontend dependencies (from project root):

```powershell
cd frontend
npm install
```

2. Start the frontend dev server (it proxies API calls to Django):

```powershell
npm start
```

3. Start Django in another terminal (from project root):

```powershell
python manage.py runserver
```

Notes:
- The React dev server is configured with a proxy to `http://127.0.0.1:8000` so calls like `fetch('/api/ai/skills/')` go to Django during development.
- We added `django-cors-headers` to `requirements.txt` and enabled CORS for development in `backend/settings.py`. Install Python dependencies with `pip install -r requirements.txt`.

