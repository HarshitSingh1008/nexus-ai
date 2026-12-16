import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App'
import { ScreenCanvas } from './components/ScreenCanvas'
import './index.css'

const isCanvasView = new URLSearchParams(window.location.search).get('view') === 'canvas'

ReactDOM.createRoot(document.getElementById('app')!).render(
  <React.StrictMode>
    {isCanvasView ? <ScreenCanvas /> : <App />}
  </React.StrictMode>
)
