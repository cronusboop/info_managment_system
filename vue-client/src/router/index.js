// src/router/index.js
import { createRouter, createWebHistory } from 'vue-router'
// 导入 InfoManage 组件（路径要和你的文件一致）
import InfoManage from '../views/InfoManage.vue'

const routes = [
  {
    path: '/', // 访问根路径 http://localhost:5173/ 时加载该组件
    name: 'InfoManage',
    component: InfoManage
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

export default router