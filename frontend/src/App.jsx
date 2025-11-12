import { useState } from 'react'
import ChatComponent from './ChatComponent'
import Sidebar from './Sidebar'
import './App.css'

function App() {
  const [currentConversationId, setCurrentConversationId] = useState(null)

  const handleConversationSelect = (conversationId) => {
    setCurrentConversationId(conversationId)
  }

  const handleNewConversation = (conversationId) => {
    setCurrentConversationId(conversationId)
  }

  return (
    <div className="min-h-screen bg-gray-100 flex">
      <div className="w-1/5 min-w-[300px] h-screen">
        <Sidebar 
          onConversationSelect={handleConversationSelect}
          currentConversationId={currentConversationId}
          onNewConversation={handleNewConversation}
        />
      </div>
      
      <div className="flex-1 h-screen">
        <ChatComponent 
          conversationId={currentConversationId}
        />
      </div>
    </div>
  )
}

export default App
