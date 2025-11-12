import { useState, useEffect } from 'react';

const Sidebar = ({ onConversationSelect, currentConversationId, onNewConversation }) => {
  const [conversations, setConversations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchConversations = async () => {
    try {
      setLoading(true);
      const response = await fetch('http://localhost:8001/conversations');
      if (!response.ok) {
        throw new Error('Failed to fetch conversations');
      }
      const data = await response.json();
      setConversations(data);
      setError(null);
    } catch (err) {
      setError(err.message);
      console.error('Error fetching conversations:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleNewConversation = async () => {
    try {
      const response = await fetch('http://localhost:8001/conversations', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          preferences: [],
          finished: false
        }),
      });

      if (!response.ok) {
        throw new Error('Failed to create conversation');
      }

      const newConversation = await response.json();
      
      await fetchConversations();
      
      if (onNewConversation) {
        onNewConversation(newConversation.conversation_id);
      }
    } catch (err) {
      console.error('Error creating conversation:', err);
      setError('Failed to create new conversation');
    }
  };

  const formatConversationDisplay = (conversation) => {
    const messageText = conversation.message_count > 0 
      ? `${conversation.message_count} message${conversation.message_count !== 1 ? 's' : ''}`
      : 'New recipe';
    
    const date = conversation.created_at 
      ? new Date(conversation.created_at).toLocaleDateString()
      : '';
    
    return { messageText, date };
  };

  useEffect(() => {
    fetchConversations();
  }, []);

  return (
    <div className="w-full h-full bg-white border-r border-gray-200 flex flex-col">
      <div className="p-4 border-b border-gray-200">
        <button
          onClick={handleNewConversation}
          className="w-full bg-blue-500 hover:bg-blue-600 text-white font-medium py-2 px-4 rounded-lg transition-colors duration-200 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2"
        >
          + Create New Recipe
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-4">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-sm font-semibold text-gray-600 uppercase tracking-wide">
            Recipes
          </h3>
          <button
            onClick={fetchConversations}
            className="text-xs text-gray-500 hover:text-gray-700 transition-colors duration-200 px-2 py-1 rounded hover:bg-gray-100"
          >
            Refresh
          </button>
        </div>

        {loading && (
          <div className="flex justify-center items-center py-8">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
          </div>
        )}

        {error && (
          <div className="bg-red-50 border border-red-200 rounded-lg p-3 mb-4">
            <p className="text-red-600 text-sm">{error}</p>
            <button
              onClick={fetchConversations}
              className="text-red-700 text-xs underline mt-1"
            >
              Try again
            </button>
          </div>
        )}

        {!loading && !error && conversations.length === 0 && (
          <div className="text-center py-8">
            <p className="text-gray-500 text-sm">No recipes yet</p>
            <p className="text-gray-400 text-xs mt-1">Create your first recipe!</p>
          </div>
        )}

        {!loading && conversations.length > 0 && (
          <div className="space-y-2">
            {conversations.map((conversation) => {
              const { messageText, date } = formatConversationDisplay(conversation);
              const isActive = currentConversationId === conversation.conversation_id;
              
              return (
                <div
                  key={conversation.conversation_id}
                  onClick={() => onConversationSelect && onConversationSelect(conversation.conversation_id)}
                  className={`p-3 rounded-lg border cursor-pointer transition-all duration-200 ${
                    isActive
                      ? 'bg-blue-50 border-blue-200 ring-2 ring-blue-100'
                      : 'bg-gray-50 border-gray-200 hover:bg-gray-100 hover:border-gray-300'
                  }`}
                >
                  <div className="flex items-start justify-between">
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 mb-1">
                        <div
                          className={`w-2 h-2 rounded-full ${
                            conversation.finished ? 'bg-gray-400' : 'bg-green-400'
                          }`}
                        />
                        <p className="text-xs text-gray-500 truncate">
                          {conversation.conversation_id.slice(-8)}
                        </p>
                      </div>
                      
                      <p className="text-sm font-medium text-gray-800 mb-1">
                        {messageText}
                      </p>
                      
                      {conversation.preferences && conversation.preferences.length > 0 && (
                        <div className="flex flex-wrap gap-1 mb-2">
                          {conversation.preferences.slice(0, 2).map((pref, index) => (
                            <span
                              key={index}
                              className="inline-block bg-gray-200 text-gray-600 text-xs px-2 py-1 rounded-full"
                            >
                              {pref}
                            </span>
                          ))}
                          {conversation.preferences.length > 2 && (
                            <span className="inline-block text-gray-500 text-xs">
                              +{conversation.preferences.length - 2}
                            </span>
                          )}
                        </div>
                      )}
                      
                      {date && (
                        <p className="text-xs text-gray-400">{date}</p>
                      )}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
};

export default Sidebar;
