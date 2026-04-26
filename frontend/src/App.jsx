import UploadPanel from "./components/UploadPanel";
import ChatPanel from "./components/ChatPanel";
import "./App.css";

function App() {
  return (
    <div className="app">
      <header>
        <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="var(--primary)" strokeWidth="2">
          <path d="M4 19.5A2.5 2.5 0 016.5 17H20" />
          <path d="M6.5 2H20v20H6.5A2.5 2.5 0 014 19.5v-15A2.5 2.5 0 016.5 2z" />
        </svg>
        <h1>RAG Knowledge Base</h1>
      </header>
      <main>
        <aside>
          <UploadPanel />
        </aside>
        <section className="chat-section">
          <ChatPanel />
        </section>
      </main>
    </div>
  );
}

export default App;
