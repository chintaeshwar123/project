ru # DriveSense AI Agent

DriveSense is an AI-powered application that lets you connect your Google Drive via OAuth, select a folder, index its documents, and chat with them using an LLM (Google Gemini). It enforces strict guardrails to only answer based on the provided documents and cites its sources.

## Tech Stack
- **Frontend**: React, Vite, TailwindCSS
- **Backend**: Python, FastAPI, LangChain, ChromaDB
- **AI**: Google Gemini (gemini-1.5-pro)

## Setup Instructions

### 1. Backend Setup
1. Open a terminal and navigate to the `backend` directory.
2. Ensure you have the `.env` file populated with your `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, and `GEMINI_API_KEY`.
3. Activate the virtual environment:
   - Windows: `.\venv\Scripts\Activate`
   - Mac/Linux: `source venv/bin/activate`
4. Run the FastAPI server:
   ```bash
   uvicorn main:app --reload
   ```
   The backend will start on `http://localhost:8000`.

### 2. Frontend Setup
1. Open a new terminal and navigate to the `frontend` directory.
2. Install dependencies (if not already done): `npm install`
3. Start the Vite development server:
   ```bash
   npm run dev
   ```
4. Open `http://localhost:5173` in your browser.

## Deployment to Live Links

To deploy this live, follow these steps:

### Backend (Render or Railway)
1. Push this repository to your GitHub account.
2. Go to [Render](https://render.com/) or [Railway](https://railway.app/).
3. Create a new "Web Service" and connect your GitHub repository.
4. Set the Root Directory to `backend`.
5. Set the Start Command to: `uvicorn main:app --host 0.0.0.0 --port $PORT`
6. Add the Environment Variables (`GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GEMINI_API_KEY`).
7. Deploy!

### Frontend (Vercel)
1. Go to [Vercel](https://vercel.com/) and click "Add New Project".
2. Import this repository from GitHub.
3. Set the Root Directory to `frontend`.
4. Ensure the Build Command is `npm run build` and Output Directory is `dist`.
5. Deploy!

**Note:** Once deployed, you will need to update your Google Cloud Console OAuth Authorized JavaScript origins and redirect URIs to match your new live URLs!
