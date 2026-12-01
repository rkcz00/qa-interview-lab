import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import App from './App'
import './styles.css'
import { initializeTheme } from './ui/themeRuntime.ts'

initializeTheme()

const root = document.getElementById('root')

if (!root) {
  throw new Error('Не найден корневой элемент приложения.')
}

createRoot(root).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
