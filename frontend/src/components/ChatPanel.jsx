
import { useState, useEffect } from "react";
import {
  Send,
  Bot,
  User,
  LoaderCircle,
  Code2
} from "lucide-react";

import API from "../services/api";
import "../styles/ChatPanel.css";

function ChatPanel({ repositoryId, repositoryName }) {
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  useEffect(() => {
  setMessages([]);
  setQuestion("");
  setLoading(false);
}, [repositoryId]);

  const handleSend = async (event) => {
    event.preventDefault();

    if (!question.trim() || loading) return;

    if (!repositoryId) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: "Please select a repository before asking a question.",
          sources: []
        }
      ]);
      return;
    }

    const currentQuestion = question.trim();

    setMessages((prev) => [
      ...prev,
      { role: "user", content: currentQuestion }
    ]);

    setQuestion("");
    setLoading(true);

    try {
      const response = await API.post("/chat", {
        question: currentQuestion,
        repository_id: repositoryId
      });

      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: response.data.answer,
          sources: response.data.sources || []
        }
      ]);

    } catch (error) {
      console.error("Chat error:", error);

      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content:
            error.response?.data?.detail ||
            "Unable to get an answer. Please try again.",
          sources: []
        }
      ]);

    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="chat-panel">

      <div className="chat-header">
        <div className="chat-heading-icon">
          <Bot size={22} />
        </div>

        <div>
          <h2>RepoSage Assistant</h2>
          <p>
            {repositoryName
              ? `Analyzing ${repositoryName}`
              : "Ask questions about your codebase"}
          </p>
        </div>

        <span className="chat-online">Online</span>
      </div>

      <div className="chat-messages">

        {messages.length === 0 && (
          <div className="chat-empty">
            <div className="empty-icon">
              <Code2 size={30} />
            </div>

            <h3>Let's understand your code.</h3>

            <p>
              Ask RepoSage anything about your selected Python repository.
            </p>

            <div className="suggested-questions">
              {[
                "How does authentication work?",
                "Explain the main entry point.",
                "How does document upload work."
              ].map((item) => (
                <button
                  key={item}
                  onClick={() => setQuestion(item)}
                >
                  {item}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((message, index) => (
          <div
            key={index}
            className={`message ${
              message.role === "user"
                ? "user-message"
                : "assistant-message"
            }`}
          >
            <div className="message-avatar">
              {message.role === "user" ? (
                <User size={17} />
              ) : (
                <Bot size={17} />
              )}
            </div>

            <div className="message-content">
              <span className="message-role">
                {message.role === "user" ? "You" : "RepoSage"}
              </span>

              <p>{message.content}</p>

              {message.sources?.length > 0 && (
                <div className="source-list">
                  <h4>Source References</h4>

                  {message.sources.map((source, sourceIndex) => (
                    <div
                      className="source-item"
                      key={`${source.file}-${source.name}-${sourceIndex}`}
                    >
                      <Code2 size={15} />

                      <div>
                        <strong>{source.name}</strong>
                        <span>{source.file}</span>
                        <small>
                          Lines {source.start_line}–{source.end_line}
                        </small>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        ))}

        {loading && (
          <div className="loading-message">
            <LoaderCircle size={18} className="loading-spinner" />
            RepoSage is analyzing your code...
          </div>
        )}

      </div>

      <form className="chat-input-area" onSubmit={handleSend}>
        <input
          type="text"
          placeholder="Ask something about your repository..."
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          disabled={loading || !repositoryId}
        />

        <button
          type="submit"
          disabled={!question.trim() || loading || !repositoryId}
        >
          <Send size={18} />
        </button>
      </form>

    </div>
  );
}

export default ChatPanel;
