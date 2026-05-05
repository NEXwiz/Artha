import { useState, useRef, useEffect } from 'react';
import { Send, Sparkles, Bot, User } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import { sendMessage } from '../api/client';

const SUGGESTIONS = [
  "How much did I spend on food last month?",
  "Any unusual transactions this week?",
  "Am I over my grocery budget?",
  "What's my current account balance?",
  "Set a budget of ₹5000 for groceries",
  "Which category do I spend the most on?",
];

export default function ChatView() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSend = async (text) => {
    const msg = text || input.trim();
    if (!msg || loading) return;

    const userMsg = { role: 'user', content: msg, time: new Date() };
    setMessages(prev => [...prev, userMsg]);
    setInput('');
    setLoading(true);

    try {
      const result = await sendMessage(msg);
      const assistantMsg = {
        role: 'assistant',
        content: result.response,
        time: new Date(),
        latency: result.latency_ms,
        toolCalls: result.tool_calls,
      };
      setMessages(prev => [...prev, assistantMsg]);
    } catch (err) {
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: `⚠️ Error: ${err.message}. Make sure the backend is running.`,
        time: new Date(),
      }]);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="chat-container">
      <div className="chat-messages">
        {messages.length === 0 && (
          <div className="empty-state">
            <div className="empty-icon">
              <Sparkles size={48} />
            </div>
            <h3>Welcome to Artha</h3>
            <p>Ask me anything about your finances. Try one of these:</p>
            <div className="suggested-queries" style={{ justifyContent: 'center', marginTop: 16 }}>
              {SUGGESTIONS.map((q, i) => (
                <button key={i} onClick={() => handleSend(q)}>{q}</button>
              ))}
            </div>
          </div>
        )}

        {messages.map((msg, i) => (
          <div key={i} className={`chat-message ${msg.role}`}>
            <div className="msg-avatar">
              {msg.role === 'assistant' ? <Bot size={18} /> : <User size={18} />}
            </div>
            <div>
              <div className="msg-content">
                <ReactMarkdown>{msg.content}</ReactMarkdown>
              </div>
              <div className="msg-meta">
                {msg.latency && `${msg.latency}ms`}
                {msg.toolCalls?.length > 0 && ` • ${msg.toolCalls.length} tool calls`}
              </div>
            </div>
          </div>
        ))}

        {loading && (
          <div className="chat-message assistant">
            <div className="msg-avatar"><Bot size={18} /></div>
            <div className="msg-content">
              <div className="loading-dots">
                <span></span><span></span><span></span>
              </div>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      <div className="chat-input-area">
        {messages.length > 0 && (
          <div className="suggested-queries">
            {SUGGESTIONS.slice(0, 3).map((q, i) => (
              <button key={i} onClick={() => handleSend(q)}>{q}</button>
            ))}
          </div>
        )}
        <div className="chat-input-wrapper">
          <textarea
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask Artha about your finances..."
            rows={1}
          />
          <button
            className="chat-send-btn"
            onClick={() => handleSend()}
            disabled={loading || !input.trim()}
          >
            <Send size={20} />
          </button>
        </div>
      </div>
    </div>
  );
}
