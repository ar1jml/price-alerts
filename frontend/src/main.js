import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import './theme.css'
import { initializeTheme } from './services/theme'

import { FontAwesomeIcon } from '@fortawesome/vue-fontawesome'
import { library } from '@fortawesome/fontawesome-svg-core'

import {
  faTags,
  faChartLine,
  faChartColumn,
  faShieldHalved,
  faArrowRight,
  faHouse,
  faBox,
  faStore,
  faUsers,
  faGear,
  faRightFromBracket,
  faMagnifyingGlass,
  faLock,
  faEye,
  faEyeSlash,
  faBell,
  faEnvelope,
  faArrowDown,
  faArrowsRotate,
  faBars,
  faCircleCheck,
  faPause,
  faTriangleExclamation,
  faXmark,
} from '@fortawesome/free-solid-svg-icons'

library.add(
  faTags,
  faChartLine,
  faChartColumn,
  faShieldHalved,
  faArrowRight,
  faHouse,
  faBox,
  faStore,
  faUsers,
  faGear,
  faRightFromBracket,
  faMagnifyingGlass,
  faLock,
  faEye,
  faEyeSlash,
  faBell,
  faEnvelope,
  faArrowDown,
  faArrowsRotate,
  faBars,
  faCircleCheck,
  faPause,
  faTriangleExclamation,
  faXmark,
)

initializeTheme()

const app = createApp(App)

app.use(router)

app.component('font-awesome-icon', FontAwesomeIcon)

app.mount('#app')

if ('serviceWorker' in navigator) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('/sw.js').catch(() => {
      // Browser push is optional; the rest of the app remains usable.
    })
  })
}