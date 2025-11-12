import { useState, useRef, useEffect } from 'react';

const ChatComponent = ({ conversationId }) => {
  const [messages, setMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [loading, setLoading] = useState(false);
  const [isConversationFinished, setIsConversationFinished] = useState(false);
  const messageIdRef = useRef(1);
  const inputRef = useRef(null);
  const messagesEndRef = useRef(null);

  const checkConversationStatus = async (convId) => {
    if (!convId) {
      setIsConversationFinished(false);
      return;
    }

    try {
      const response = await fetch(`http://localhost:8001/conversations/${convId}`);
      if (!response.ok) {
        throw new Error('Failed to load conversation details');
      }
      const conversation = await response.json();
      setIsConversationFinished(conversation.finished || false);
    } catch (error) {
      console.error('Error checking conversation status:', error);
      setIsConversationFinished(false);
    }
  };

  const loadConversationMessages = async (convId) => {
    if (!convId) {
      setMessages([]);
      setIsConversationFinished(false);
      return;
    }

    try {
      setLoading(true);
      
      const [messagesResponse, conversationResponse] = await Promise.all([
        fetch(`http://localhost:8001/conversations/${convId}/messages`),
        fetch(`http://localhost:8001/conversations/${convId}`)
      ]);

      if (!messagesResponse.ok || !conversationResponse.ok) {
        throw new Error('Failed to load conversation data');
      }

      const [messagesData, conversationData] = await Promise.all([
        messagesResponse.json(),
        conversationResponse.json()
      ]);
      
      const formattedMessages = messagesData.map((msg, index) => ({
        id: index + 1,
        text: msg.message,
        sender: msg.sender,
        imageUrl: msg.image_url || null,
        timestamp: new Date(msg.created_at)
      }));

      setMessages(formattedMessages);
      setIsConversationFinished(conversationData.finished || false);
      messageIdRef.current = formattedMessages.length + 1;
    } catch (error) {
      console.error('Error loading conversation messages:', error);
      setMessages([]);
      setIsConversationFinished(false);
    } finally {
      setLoading(false);
    }
  };

  const scrollToBottomAndFocus = () => {
    if (messagesEndRef.current) {
      messagesEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
    setTimeout(() => {
      if (inputRef.current && !isStreaming) {
        inputRef.current.focus();
      }
    }, 100);
  };

  useEffect(() => {
    scrollToBottomAndFocus();
  }, [messages]);

  useEffect(() => {
    loadConversationMessages(conversationId);
  }, [conversationId]);

  const handleSendMessage = async (e) => {
    e.preventDefault();
    if (!inputMessage.trim() || isStreaming || !conversationId || isConversationFinished) return;

    const userMessage = {
      id: messageIdRef.current++,
      text: inputMessage,
      sender: "user",
      timestamp: new Date()
    };

    setMessages(prev => [...prev, userMessage]);
    const currentMessage = inputMessage;
    setInputMessage('');
    setIsStreaming(true);

    const botMessageId = messageIdRef.current++;
    const botMessage = {
      id: botMessageId,
      text: "",
      sender: "bot",
      timestamp: new Date(),
      isStreaming: true
    };

    setMessages(prev => [...prev, botMessage]);

    try {
      const response = await fetch('http://localhost:8001/chat/stream', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ 
          message: currentMessage,
          conversation_id: conversationId 
        }),
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();

      while (true) {
        const { done, value } = await reader.read();
        
        if (done) break;

        const chunk = decoder.decode(value);
        const lines = chunk.split('\n');

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const data = JSON.parse(line.slice(6));
              
              if (data.type === 'status') {
                setMessages(prev => 
                  prev.map(msg => 
                    msg.id === botMessageId 
                      ? { ...msg, text: `🤖 ${data.content}`, isStatus: true }
                      : msg
                  )
                );
              } else if (data.type === 'chunk') {
                setMessages(prev => {
                  const updated = prev.map(msg => 
                    msg.id === botMessageId 
                      ? { 
                          ...msg, 
                          text: msg.isStatus ? data.content : msg.text + data.content,
                          isStatus: false
                        }
                      : msg
                  );
                  return updated;
                });
              } else if (data.type === 'new_message') {
                const newMessageId = Date.now() + 1;
                
                setMessages(prev => [
                  ...prev,
                  {
                    id: newMessageId,
                    text: data.content,
                    sender: 'bot',
                    timestamp: new Date(),
                    imageUrl: data.image_url,
                    selectedRecipe: data.selected_recipe,
                    isStreaming: false,
                    isStatus: false
                  }
                ]);
              } else if (data.type === 'conversation_finished') {
                setIsConversationFinished(true);
              } else if (data.type === 'end') {
                setMessages(prev => {
                  const updatedMessages = prev.map(msg => 
                    msg.id === botMessageId 
                      ? { ...msg, isStreaming: false }
                      : msg
                  );
                  
                  return updatedMessages;
                });
                break;
              }
            } catch (error) {
              console.error('Error parsing JSON:', error);
            }
          }
        }
      }
    } catch (error) {
      console.error('Error streaming response:', error);
      const errorMessage = "Sorry, I encountered an error. Please try again.";
      setMessages(prev => {
        const updatedMessages = prev.map(msg => 
          msg.id === botMessageId 
            ? { ...msg, text: errorMessage, isStreaming: false }
            : msg
        );

        if (conversationId) {
          fetch('http://localhost:8001/messages', {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
            },
            body: JSON.stringify({
              conversation_id: conversationId,
              sender: "bot",
              message: errorMessage
            }),
          }).catch(err => console.error('Error saving error message:', err));
        }

        return updatedMessages;
      });
    } finally {
      setIsStreaming(false);
      setTimeout(() => {
        if (inputRef.current) {
          inputRef.current.focus();
        }
      }, 100);
    }
  };

  const formatTime = (date) => {
    return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  };

  const formatMessageText = (text) => {
    if (!text) return '';
    
    let formatted = text
      // Handle bold text with **
      .replace(/\*\*(.*?)\*\*/g, '<strong class="font-semibold text-gray-800">$1</strong>')
      // Handle titles and headers with proper styling
      .replace(/^(Title:|Source:|Link:)\s*(.*)/gm, '<div class="mb-2"><strong class="text-blue-600">$1</strong> <span class="text-gray-700">$2</span></div>')
      // Handle main section headers
      .replace(/^(Ingredients:|Directions:|Instructions:|Helpful Tips:)/gm, '<div class="mt-6 mb-3"><strong class="text-lg font-semibold text-green-600 border-b border-green-200 pb-1 block">$1</strong></div>')
      // Handle numbered lists with better formatting
      .replace(/^(\d+\.\s)(.*)/gm, '<div class="mb-2 flex"><strong class="text-blue-500 mr-2 min-w-6">$1</strong><span class="flex-1">$2</span></div>')
      // Handle bullet points with ingredients
      .replace(/^(-\s)(.*)/gm, '<div class="mb-1 flex items-start"><span class="text-green-500 mr-2 mt-1">•</span><span class="flex-1">$2</span></div>')
      // Handle paragraphs - double line breaks become proper spacing
      .replace(/\n\n/g, '<div class="mb-4"></div>')
      // Single line breaks become smaller spacing  
      .replace(/\n/g, '<br>');
    
    return formatted;
  };

  if (!conversationId) {
    return (
      <div className="flex flex-col h-screen w-full bg-gray-50">
        <div className="bg-white border-b border-gray-200 px-6 py-4 shadow-sm">
          <h1 className="text-xl font-semibold text-gray-800">TastyAI</h1>
          <p className="text-sm text-gray-500">Select or create a recipe to get started</p>
        </div>
        <div className="flex-1 flex items-center justify-center">
          <div className="text-center">
            <div className="w-24 h-24 mx-auto mb-4 bg-gray-200 rounded-full flex items-center justify-center">
              <svg className="w-12 h-12 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
              </svg>
            </div>
            <h3 className="text-lg font-medium text-gray-800 mb-2">No conversation selected</h3>
            <p className="text-gray-500">Choose an existing conversation or create a new one to start chatting</p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col h-screen w-full bg-gray-50">
      <div className="bg-white border-b border-gray-200 px-6 py-4 shadow-sm">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-xl font-semibold text-gray-800">TastyAI</h1>
            <p className="text-sm text-gray-500">
              {conversationId ? `Conversation: ${conversationId.slice(-8)}...` : 'Ask me anything!'}
            </p>
          </div>
          {isConversationFinished && (
            <div className="flex items-center gap-2">
              <div className="w-2 h-2 bg-red-400 rounded-full"></div>
              <span className="text-sm text-red-600 font-medium">Finished</span>
            </div>
          )}
        </div>
      </div>

      <div className="flex-1 overflow-y-auto px-6 py-4 space-y-4">
        {loading && (
          <div className="flex justify-center items-center py-8">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
            <span className="ml-2 text-gray-500">Loading messages...</span>
          </div>
        )}
        
        {!loading && messages.length === 0 && (
          <div className="flex items-center justify-center h-full">
            <div className="text-center">
              <p className="text-gray-500 text-lg mb-2">Start a new recipe!</p>
              <p className="text-gray-400 text-sm">Type a message below to get started.</p>
            </div>
          </div>
        )}
        
        {!loading && messages.map((message) => (
          <div
            key={message.id}
            className={`flex ${message.sender === 'user' ? 'justify-end' : 'justify-start'}`}
          >
            <div
              className={`max-w-xs lg:max-w-4xl px-4 py-3 rounded-lg shadow-sm ${
                message.sender === 'user'
                  ? 'bg-blue-500 text-white'
                  : 'bg-white text-gray-800 border border-gray-200'
              }`}
            >
              <div className="text-sm">
                <div 
                  dangerouslySetInnerHTML={{ 
                    __html: formatMessageText(message.text) 
                  }}
                />
                {message.isStreaming && (
                  <span className="inline-block w-2 h-4 bg-gray-400 ml-1 animate-pulse">|</span>
                )}
              </div>
              
              {message.imageUrl && (
                <div className="mt-3">
                  <img 
                    src={message.imageUrl} 
                    alt={message.selectedRecipe || "Recipe image"}
                    className="max-w-full h-auto rounded-lg shadow-sm"
                    onError={(e) => {
                      e.target.style.display = 'none';
                    }}
                  />
                  {message.selectedRecipe && (
                    <p className="text-xs text-gray-500 mt-1 italic">
                      {message.selectedRecipe}
                    </p>
                  )}
                </div>
              )}
              
              <p
                className={`text-xs mt-1 ${
                  message.sender === 'user' ? 'text-blue-100' : 'text-gray-500'
                }`}
              >
                {formatTime(message.timestamp)}
                {message.isStreaming && ' • AI is working...'}
              </p>
            </div>
          </div>
        ))}
        
        <div ref={messagesEndRef} />
      </div>

      <div className="bg-white border-t border-gray-200 px-6 py-4">
        <form onSubmit={handleSendMessage} className="flex space-x-3">
          <input
            ref={inputRef}
            type="text"
            value={inputMessage}
            onChange={(e) => setInputMessage(e.target.value)}
            placeholder={
              !conversationId 
                ? "Select a conversation to start chatting..." 
                : isConversationFinished
                  ? "This conversation has been finished..."
                : isStreaming 
                  ? "Bot is typing..." 
                  : "Type your message..."
            }
            disabled={isStreaming || !conversationId || isConversationFinished}
            className={`flex-1 border border-gray-300 rounded-lg px-4 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent ${
              isStreaming || !conversationId || isConversationFinished ? 'bg-gray-100 cursor-not-allowed' : ''
            }`}
          />
          <button
            type="submit"
            disabled={isStreaming || !inputMessage.trim() || !conversationId || isConversationFinished}
            className={`font-medium py-2 px-6 rounded-lg transition-colors duration-200 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2 ${
              isStreaming || !inputMessage.trim() || !conversationId || isConversationFinished
                ? 'bg-gray-400 cursor-not-allowed text-gray-200'
                : 'bg-blue-500 hover:bg-blue-600 text-white'
            }`}
          >
            {isStreaming ? 'Sending...' : 'Send'}
          </button>
        </form>
      </div>
    </div>
  );
};

export default ChatComponent;
