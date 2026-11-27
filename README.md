# Spotify_AI_Memory
🎵 MelodyMind – AI-Powered Spotify Memory Assistant

## 1. Project Overview

MelodyMind is an AI-powered Spotify music assistant that combines conversational AI, persistent memory, Retrieval-Augmented Generation (RAG), and Spotify integration.

The application allows users to interact with an AI assistant, retrieve relevant memories, connect music-related requests with Spotify, and maintain listening-related information.

*Tech Stack:* Python, FastAPI, React, PostgreSQL, LangChain, Gemini, MCP, RAG and Spotify API.

## 2. Business Problem

Traditional music applications primarily depend on manual searching and browsing.

Users may face difficulties:

- Finding songs using natural language.
- Remembering previous music preferences and conversations.
- Connecting their listening history with personalized AI interactions.
- Accessing music-related information through a single conversational interface.

MelodyMind addresses these challenges through an AI-powered conversational music experience.

## 3. Product Goal

The goal of MelodyMind is to develop an intelligent music assistant that:

- Understands natural-language music requests.
- Maintains persistent conversational memory.
- Retrieves relevant information from stored memories.
- Integrates with Spotify for music-related operations.
- Supports music playback through Spotify integration.
- Provides a personalized user experience.

## 4. Key Features

- User registration and login.
- AI-powered conversational assistant.
- Persistent conversation memory.
- Retrieval-Augmented Generation (RAG).
- Relevant memory retrieval.
- Spotify API integration.
- Spotify music search and playback.
- Automatic Spotify listening-history synchronization.
- PostgreSQL database integration.
- Interactive React dashboard.
- FastAPI backend.

## 5. System Architecture

MelodyMind uses a full-stack architecture.

text
             USER
               |
               v
        REACT FRONTEND
               |
               v
         FASTAPI BACKEND
               |
       +-------+--------+
       |                |
       v                v
   AI WORKFLOW      SPOTIFY API
       |                |
       v                v
   LANGCHAIN       MUSIC OPERATIONS
       |
       v
    RAG PIPELINE
       |
       v
  MEMORY RETRIEVAL
       |
       v
  POSTGRESQL DATABASE


### Architecture Components

- React: User interface and dashboard.
- FastAPI: Backend API and application logic.
- LangChain: AI workflow orchestration.
- Gemini: Configured LLM provider.
- RAG: Relevant memory retrieval.
- MCP: Model Context Protocol integration.
- PostgreSQL: Persistent application storage.
- Spotify API: Music-related integration.

## 6. AI Workflow Explanation

The AI workflow processes user requests using conversational context and stored memories.

1. User enters a message through the React interface.
2. The frontend sends the request to FastAPI.
3. The backend processes the request.
4. The RAG pipeline retrieves relevant stored memories.
5. LangChain coordinates the AI workflow.
6. The configured LLM generates a context-aware response.
7. If a music operation is requested, the Spotify integration handles the supported operation.
8. Conversation and relevant application data are stored in PostgreSQL.
9. The response is returned to the frontend.

### RAG Workflow

text
User Query
    |
    v
Query Processing
    |
    v
Memory Retrieval
    |
    v
Relevant Context
    |
    v
LLM Processing
    |
    v
AI Response


### MCP Integration

The Model Context Protocol (MCP) provides a structured way for the AI system to interact with supported application tools and capabilities.

## 7. Tools and Technologies Used

| Category             | Technology               |
| -------------------- | ------------------------ |
| Programming Language | Python, JavaScript       |
| Frontend             | React, Vite              |
| Backend              | FastAPI                  |
| Database             | PostgreSQL, Neon         |
| ORM                  | SQLAlchemy               |
| LLM                  | Google Gemini            |
| AI Framework         | LangChain                |
| AI Protocol          | MCP                      |
| AI Architecture      | RAG                      |
| Music Integration    | Spotify API              |
| Playback             | Spotify Web Playback SDK |
| Deployment           | Render                   |
| Version Control      | Git, GitHub              |

## 8. Data Sources Used

The application uses the following data sources:

1. Spotify API – Music-related information and supported operations.
2. Spotify Listening Activity – Listening records synchronized through the application.
3. User Conversations – Messages and information provided by users.
4. PostgreSQL Database – Persistent user, memory and listening-related records.

The project uses application data and external APIs rather than claiming to train an AI model on a separate dataset.

## 9. How to Run Locally

### Prerequisites

- Python 3.11 or compatible version.
- Node.js and npm.
- PostgreSQL or Neon PostgreSQL.
- Spotify Developer account.
- Required AI API credentials.

### Step 1: Clone Repository

bash
git clone https://github.com/ANIKET7796473/MelodyMind-AI-Spotify-Assistant.git

cd MelodyMind-AI-Spotify-Assistant


### Step 2: Create Virtual Environment

bash
python -m venv .venv


Activate on Windows:

powershell
.venv\Scripts\activate


### Step 3: Install Dependencies

bash
pip install -r requirements.txt


### Step 4: Configure Environment Variables

Create a .env file in the project root and add the required credentials.

### Step 5: Start Backend

bash
python -m uvicorn app.main:app --reload


Backend URL:

text
http://127.0.0.1:8000


API documentation:

text
http://127.0.0.1:8000/docs


### Step 6: Start Frontend

Open another terminal:

bash
cd frontend
npm install
npm run dev


Open the local frontend URL displayed by Vite.

## 10. Environment Variables

Create a .env file in the project root.

Example:

env
DATABASE_URL=your_postgresql_connection_string

GEMINI_API_KEY=your_gemini_api_key

SPOTIFY_CLIENT_ID=your_spotify_client_id
SPOTIFY_CLIENT_SECRET=your_spotify_client_secret

JWT_SECRET_KEY=your_jwt_secret_key


Add other variables if required by your actual implementation.

*Security Guidelines:*

- Never upload your actual .env file to GitHub.
- Never expose API keys in frontend code.
- Use environment variables in Render.
- Add .env to .gitignore.

## 11. Live Demo

*Live Application:* Add your successful Render deployment URL here.

text
https://melodymind-1.onrender.com/


## 12. Application Screenshots
## 12. Project Presentation

📊 *MelodyMind – AI-Powered Spotify Memory Assistant*

[Click here to view the Project Presentation](https://drive.google.com/file/d/1FzTEBV6HOgOA0vPnlG1J4d_Kam2B12iQ/view?usp=sharing)



Add your application screenshots in a folder named screenshots.

Recommended screenshots:
markdown
Recommended screenshots:

1. Login/Registration page.["C:\Users\kolek\OneDrive\Desktop\login.png"]
2. Main dashboard.["C:\Users\kolek\OneDrive\Desktop\dashboard.png"]
3. AI chat interface.["C:\Users\kolek\OneDrive\Desktop\geminiresponse.png"]
4. Spotify music playback.["C:\Users\kolek\OneDrive\Desktop\musiicprofile.png"
5. Memory management.["C:\Users\kolek\OneDrive\Desktop\memory.png"]
6. Listening history.["C:\Users\kolek\OneDrive\Desktop\history.png"]
7. Neon Database:["C:\Users\kolek\OneDrive\Desktop\neondatabase.png"]



## 13. API Details

The backend is developed using FastAPI.

Swagger API documentation:

text
http://127.0.0.1:8000/docs


Use Swagger UI to explore the available API endpoints.

Document the actual routes from the application:

| Method       | Endpoint            | Description                                         |
| ------------ | ------------------- | --------------------------------------------------- |
| GET          | /docs             | Interactive API documentation                       |
| Other routes | Refer to Swagger UI | Authentication, chat, memory and Spotify operations |

Add the exact endpoint paths, request parameters and response examples from the running application.

## 14. Evaluation Approach

The application can be evaluated through functional, AI and integration testing.

### Functional Testing

- User registration and login.
- Database connectivity.
- AI chat response generation.
- Memory storage and retrieval.
- Listening-history synchronization.

### AI Evaluation

- Relevance of retrieved memories.
- Relevance of generated responses.
- Correct use of conversational context.
- Correct selection of supported tools.

### Integration Testing

- Spotify authentication.
- Spotify music search.
- Spotify playback.
- PostgreSQL data persistence.

### Performance Testing

- API response time.
- Database response time.
- Backend memory consumption.
- Application startup reliability.

Actual test results and measured metrics should be added after testing.

## 15. Known Limitations

- Spotify features depend on valid credentials, permissions and supported playback conditions.
- Some playback functionality may require an eligible Spotify account.
- AI responses may occasionally be inaccurate.
- RAG performance depends on memory quality and retrieval relevance.
- External API availability and rate limits can affect the application.
- Memory-intensive AI libraries may require additional server resources.
- Internet connectivity is required for external integrations.

## 16. Team Contribution

### 1. Aniket Kolekar – AI Integration & Full-Stack Development

- Designed and developed the MelodyMind AI-powered music assistant.
- Developed the frontend using React and JavaScript.
- Developed backend services and REST APIs using Python and FastAPI.
- Developed AI conversational workflows using LangChain and Gemini.
- Implemented Retrieval-Augmented Generation (RAG) for memory retrieval.
- Integrated Model Context Protocol (MCP) for AI tool interactions.
- Integrated Spotify API for music search and playback.
- Implemented Spotify listening-history synchronization.
- Worked on user authentication and authorization.
- Managed source code using Git and GitHub.
- Contributed to application testing, deployment and documentation.

### 2. Adarsh Kumar – Backend Development & File Handling

- Worked on backend development using Python and FastAPI.
- Implemented backend business logic and API functionality.
- Developed file handling and file management operations.
- Worked on file reading, writing and processing.
- Integrated backend components with frontend services.
- Assisted in API integration and backend debugging.
- Contributed to backend testing and application maintenance.

### 3. Raja Rathor – SQL Database Management & Error Handling

- Designed and managed SQL database operations using PostgreSQL.
- Integrated Neon PostgreSQL for persistent data storage.
- Worked with SQL queries and database operations.
- Managed database connections and data retrieval.
- Implemented error handling and exception handling.
- Identified and debugged database-related errors.
- Worked on data validation and database reliability.
- Contributed to database testing and optimization.

### 4. Neha Pandey – Backend Support, Integration & Testing

- Assisted in backend development using Python and FastAPI.
- Worked on backend API integration and application functionality.
- Assisted with SQL database connectivity and data management.
- Contributed to file handling and data processing.
- Assisted in error handling, debugging and exception management.
- Performed frontend and backend integration testing.
- Identified application issues and supported troubleshooting.
- Contributed to project documentation and maintenance.

## Future Improvements

- Improve memory retrieval quality.
- Enhance AI response evaluation.
- Improve backend performance.
- Add more music-related AI capabilities.
- Improve monitoring and error handling.

## License

Add your selected open-source license here. No license is specified until one is selected.

---

*Built with ❤️ using Python, React, AI and Spotify.*
