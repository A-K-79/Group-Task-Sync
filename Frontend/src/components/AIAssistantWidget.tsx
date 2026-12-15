import React, { useState, useRef, useEffect } from 'react';
import { useAuth } from '@/contexts/AuthContext';
import { useProjects } from '@/contexts/ProjectContext';
import { apiRequest } from '@/lib/api';
import { Bot, Sparkles, X, Send, Loader2, CheckCircle2, XCircle, UserCheck, RefreshCw } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  actions?: { tool: string; args: any; result: any }[];
  timestamp: string;
}

export const AIAssistantWidget: React.FC = () => {
  const { user, token } = useAuth();
  const { refreshProjects } = useProjects();
  const [isOpen, setIsOpen] = useState(false);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [messages, setMessages] = useState<Message[]>([]);
  const chatEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (chatEndRef.current) {
      chatEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [messages, loading]);

  if (!user || !token) return null;

  const isAdmin = user.isAdmin;

  const quickPrompts = isAdmin
    ? [
        'Summarize project health',
        'Who is in project 1?',
        'Create task "Code Review" in project 1',
      ]
    : [
        'What are my pending tasks?',
        'Add subtask "Write unit tests" to task 1',
        'Summarize my workload',
      ];

  const handleSend = async (textToSend?: string) => {
    const text = (textToSend || input).trim();
    if (!text || loading) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      role: 'user',
      content: text,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    };

    setMessages((prev) => [...prev, userMessage]);
    if (!textToSend) setInput('');
    setLoading(true);

    try {
      const history = [...messages, userMessage].map((m) => ({
        role: m.role,
        content: m.content,
      }));

      const res = await apiRequest<{
        reply: string;
        actions?: { tool: string; args: any; result: any }[];
        data_changed?: boolean;
      }>('/assistant/chat', {
        method: 'POST',
        token,
        body: { messages: history },
      });

      const assistantMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: res.reply || 'Task completed.',
        actions: res.actions,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      };

      setMessages((prev) => [...prev, assistantMessage]);

      if (res.data_changed) {
        await refreshProjects();
      }
    } catch (err: any) {
      setMessages((prev) => [
        ...prev,
        {
          id: (Date.now() + 1).toString(),
          role: 'assistant',
          content: err.message || 'Sorry, I ran into an error connecting to the assistant.',
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed bottom-5 right-5 z-50 font-sans">
      {!isOpen && (
        <Button
          onClick={() => setIsOpen(true)}
          className="h-14 w-14 rounded-full shadow-xl bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-700 hover:to-violet-700 text-white flex items-center justify-center p-0 transition-transform transform hover:scale-105"
          title="Open AI Assistant"
        >
          <div className="relative">
            <Bot className="h-7 w-7" />
            <Sparkles className="h-3.5 w-3.5 text-amber-300 absolute -top-1 -right-1 animate-pulse" />
          </div>
        </Button>
      )}

      {isOpen && (
        <div className="w-[380px] sm:w-[420px] h-[540px] bg-background border border-border rounded-2xl shadow-2xl flex flex-col overflow-hidden animate-in fade-in slide-in-from-bottom-5 duration-200">
          {/* Header */}
          <div className="bg-gradient-to-r from-indigo-600 to-violet-600 text-white p-4 flex items-center justify-between shadow-sm">
            <div className="flex items-center space-x-3">
              <div className="p-2 bg-white/15 rounded-xl backdrop-blur-sm">
                <Bot className="h-6 w-6 text-white" />
              </div>
              <div>
                <div className="flex items-center space-x-2">
                  <h3 className="font-semibold text-sm">Sync AI Assistant</h3>
                  <Badge variant="secondary" className="bg-white/20 text-white text-[10px] px-1.5 py-0 h-4">
                    {isAdmin ? 'Admin Aide' : 'Member Aide'}
                  </Badge>
                </div>
                <p className="text-[11px] text-indigo-100 flex items-center gap-1">
                  <UserCheck className="h-3 w-3 inline" /> Private to {user.name}
                </p>
              </div>
            </div>
            <Button
              variant="ghost"
              size="icon"
              onClick={() => setIsOpen(false)}
              className="text-white hover:bg-white/20 h-8 w-8 rounded-full"
            >
              <X className="h-5 w-5" />
            </Button>
          </div>

          {/* Messages Area */}
          <div className="flex-1 overflow-y-auto p-4 space-y-4 bg-muted/30">
            {messages.length === 0 && (
              <div className="text-center py-6 px-2 space-y-3">
                <div className="h-12 w-12 rounded-full bg-indigo-100 text-indigo-600 dark:bg-indigo-950 dark:text-indigo-400 flex items-center justify-center mx-auto">
                  <Sparkles className="h-6 w-6" />
                </div>
                <div>
                  <h4 className="font-medium text-sm text-foreground">Hi {user.name}! 👋</h4>
                  <p className="text-xs text-muted-foreground mt-1">
                    I'm your private assistant. Ask me to check tasks, summarize project workload, or perform actions for you.
                  </p>
                </div>
                <div className="pt-2">
                  <p className="text-[11px] font-medium text-muted-foreground mb-2 text-left">Quick Actions:</p>
                  <div className="flex flex-wrap gap-1.5 justify-start">
                    {quickPrompts.map((prompt, i) => (
                      <button
                        key={i}
                        onClick={() => handleSend(prompt)}
                        className="text-xs bg-background hover:bg-indigo-50 dark:hover:bg-indigo-950 border border-border text-foreground px-2.5 py-1.5 rounded-lg transition-colors text-left"
                      >
                        {prompt}
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            )}

            {messages.map((msg) => (
              <div
                key={msg.id}
                className={`flex flex-col ${msg.role === 'user' ? 'items-end' : 'items-start'}`}
              >
                <div
                  className={`max-w-[85%] rounded-2xl px-4 py-2.5 text-xs sm:text-sm leading-relaxed ${
                    msg.role === 'user'
                      ? 'bg-indigo-600 text-white rounded-br-none'
                      : 'bg-background border border-border text-foreground shadow-sm rounded-bl-none'
                  }`}
                >
                  <div className="whitespace-pre-wrap">{msg.content}</div>

                  {msg.actions && msg.actions.length > 0 && (
                    <div className="mt-2.5 pt-2 border-t border-border/50 space-y-1">
                      {msg.actions.map((act, idx) => {
                        const isError = act.result?.status === 'error';
                        return (
                          <div
                            key={idx}
                            className={`flex items-center gap-1.5 text-[11px] rounded px-2 py-1 ${
                              isError ? 'text-red-600 bg-red-50 dark:bg-red-950/30' : 'text-muted-foreground bg-muted/50'
                            }`}
                          >
                            {isError ? (
                              <XCircle className="h-3.5 w-3.5 text-red-500 shrink-0" />
                            ) : (
                              <CheckCircle2 className="h-3.5 w-3.5 text-emerald-500 shrink-0" />
                            )}
                            <span className="font-mono text-[10px] uppercase font-bold text-foreground">
                              {act.tool}:
                            </span>
                            <span className="truncate">{act.result?.message || 'Executed'}</span>
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>
                <span className="text-[10px] text-muted-foreground mt-1 px-1">{msg.timestamp}</span>
              </div>
            ))}

            {loading && (
              <div className="flex items-center space-x-2 text-muted-foreground text-xs bg-background border border-border rounded-xl px-3 py-2 w-fit">
                <Loader2 className="h-3.5 w-3.5 animate-spin text-indigo-600" />
                <span>Thinking & executing...</span>
              </div>
            )}
            <div ref={chatEndRef} />
          </div>

          {/* Input Footer */}
          <div className="p-3 border-t border-border bg-background flex items-center space-x-2">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleSend()}
              placeholder={isAdmin ? "Ask admin assistant (e.g. create task)..." : "Ask member assistant..."}
              className="flex-1 bg-muted/50 border border-input rounded-xl px-3.5 py-2 text-xs sm:text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 text-foreground"
              disabled={loading}
            />
            <Button
              onClick={() => handleSend()}
              disabled={!input.trim() || loading}
              size="icon"
              className="h-9 w-9 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white shrink-0"
            >
              <Send className="h-4 w-4" />
            </Button>
          </div>
        </div>
      )}
    </div>
  );
};
