import { createApp } from 'vue'
import App from './App.vue'
// 1. 导入路由实例
import router from './router/index.js'
// Element Plus 相关导入
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import { Search, Refresh, Delete, View } from '@element-plus/icons-vue'

const app = createApp(App)
// 2. 注册路由（这一步不能少！）
app.use(router)
app.use(ElementPlus)
// 注册全局图标（可选，避免组件内重复导入）
app.component('Search', Search)
app.component('Refresh', Refresh)
app.component('Delete', Delete)
app.component('View', View)

app.mount('#app')