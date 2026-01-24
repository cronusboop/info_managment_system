<template>
  <div class="device-list-container">
    <!-- 头部：面包屑+角色信息+操作按钮 -->
    <div class="header-wrapper">
      <el-breadcrumb separator="/" class="breadcrumb">
        <el-breadcrumb-item :to="{ path: '/' }">首页</el-breadcrumb-item>
        <el-breadcrumb-item>设备列表</el-breadcrumb-item>
      </el-breadcrumb>
      <div class="role-info">
        <el-tag type="info" icon="i-ep-user">{{ currentUser.roleName }}</el-tag>
        <span class="username">{{ currentUser.name }}</span>
      </div>
    </div>

    <!-- 筛选+操作栏 -->
    <div class="filter-bar" v-if="!loading">
      <div class="filter-group">
        <el-input 
          v-model="searchForm.keyword" 
          placeholder="输入设备编号/名称搜索" 
          prefix-icon="i-ep-search"
          size="small"
          class="mr-2"
          @input="handleSearch"
        />
        <el-select 
          v-model="searchForm.status" 
          placeholder="运行状态" 
          size="small"
          class="mr-2"
          @change="handleSearch"
        >
          <el-option label="全部" value="" />
          <el-option label="运行中" value="1" />
          <el-option label="待机" value="2" />
          <el-option label="故障" value="3" />
          <el-option label="停机" value="4" />
        </el-select>
        <el-select 
          v-model="searchForm.productionLine" 
          placeholder="所属产线" 
          size="small"
          @change="handleSearch"
        >
          <el-option label="全部" value="" />
          <el-option label="成型产线" value="成型产线" />
          <el-option label="焊接产线" value="焊接产线" />
          <el-option label="机加工产线" value="机加工产线" />
        </el-select>
      </div>
      <div class="action-group">
        <el-button 
          type="default" 
          size="small" 
          icon="i-ep-refresh"
          @click="refreshData"
          :loading="refreshing"
        >
          刷新
        </el-button>
        <el-button 
          v-if="hasPermission('admin')"
          type="success" 
          size="small" 
          icon="i-ep-download"
          @click="exportExcel"
        >
          导出数据
        </el-button>
      </div>
    </div>

    <!-- 权限控制：管理员可见批量操作按钮 -->
    <div class="batch-opt" v-if="hasPermission('admin') && !loading">
      <el-button type="primary" icon="i-ep-setting">批量配置</el-button>
      <el-button type="warning" icon="i-ep-warning">异常核查</el-button>
      <el-button type="success" icon="i-ep-user">人员排班</el-button>
    </div>

    <!-- 设备列表表格（美化+加载状态+人员提示） -->
    <el-card shadow="hover" class="list-card">
      <el-skeleton loading="loading" :rows="5" v-if="loading"></el-skeleton>
      <el-table 
        v-else
        :data="filteredDeviceList" 
        border 
        style="width: 100%" 
        @row-click="toDeviceDetail"
        :header-cell-style="{ background: '#f8fafc', color: '#334155', fontWeight: 600 }"
        :row-style="{ cursor: 'pointer' }"
        row-class-name="table-row"
        v-loading="tableLoading"
        element-loading-text="数据加载中..."
        element-loading-spinner="i-ep-loading"
      >
        <el-table-column type="selection" width="55" />
        <el-table-column prop="deviceNo" label="设备编号" width="120" />
        <el-table-column prop="deviceName" label="设备名称" min-width="180" />
        <el-table-column prop="productionLine" label="所属产线" width="150" />
        <el-table-column prop="runStatus" label="运行状态" width="180">
          <template #default="scope">
            <el-tag 
              :type="getStatusTagType(scope.row.runStatus)"
              effect="dark"
              class="status-tag"
            >
              <el-icon :icon="getStatusIcon(scope.row.runStatus)" class="mr-1" />
              {{ getStatusText(scope.row.runStatus) }}
              <el-tag 
                v-if="scope.row.runStatus === 3" 
                size="mini" 
                type="danger" 
                class="ml-1 blink-tag"
              >
                告警
              </el-tag>
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="guardian" label="当前值守人" width="150">
          <template #default="scope">
            <el-avatar :src="scope.row.guardian.avatar" size="small" class="mr-1" />
            {{ scope.row.guardian.name }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200">
          <template #default="scope">
            <el-button 
              type="primary" 
              size="small" 
              @click="toDeviceDetail(scope.row)"
              icon="i-ep-view"
              class="btn-view"
            >
              查看详情
            </el-button>
            <el-button 
              v-if="hasPermission(['admin', 'operator'])"
              type="warning" 
              size="small" 
              @click.stop="toExceptionTrack(scope.row)"
              icon="i-ep-search"
              class="ml-1 btn-track"
            >
              异常追查
            </el-button>
          </template>
        </el-table-column>
      </el-table>
      <div v-if="!loading && filteredDeviceList.length === 0" class="empty-state">
        <el-empty description="暂无设备数据" image-size="80">
          <el-button type="primary" size="small" @click="refreshData">刷新数据</el-button>
        </el-empty>
      </div>
      
      <!-- 分页组件 -->
      <div class="pagination-wrapper" v-if="!loading && deviceList.length > 0">
        <el-pagination
          v-model:current-page="pagination.pageNum"
          v-model:page-size="pagination.pageSize"
          :page-sizes="[5, 10, 20]"
          :total="deviceList.length"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
          background
        />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { reactive, ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
// 修复：改用批量导入Element Plus图标（解决导出不存在的问题）
import * as ElementPlusIconsVue from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'

const router = useRouter()
const loading = ref(true)       // 页面初始加载状态
const refreshing = ref(false)   // 刷新按钮加载状态
const tableLoading = ref(false) // 表格加载状态

// 分页配置
const pagination = reactive({
  pageNum: 1,    // 当前页码
  pageSize: 5    // 每页条数
})

// 搜索筛选表单
const searchForm = reactive({
  keyword: '',        // 关键词（设备编号/名称）
  status: '',         // 运行状态
  productionLine: ''  // 所属产线
})

// 模拟当前登录用户（实际从权限系统获取）
const currentUser = reactive({
  id: 1,
  name: '张三',
  role: 'admin',      // 角色：admin/operator/viewer
  roleName: '管理员'
})

// 模拟设备列表数据
const deviceList = reactive([
  { 
    deviceNo: 1001,
    deviceName: '旋压机床',
    productionLine: '成型产线',
    runStatus: 1,
    guardian: { id: 101, name: '李四', avatar: 'https://cube.elemecdn.com/0/88/03b0d39583f48206768a7534e55bcpng.png' }
  },
  { 
    deviceNo: 1002,
    deviceName: '大型焊接机床',
    productionLine: '焊接产线',
    runStatus: 3,
    guardian: { id: 102, name: '王五', avatar: 'https://cube.elemecdn.com/9/c2/f0ee8a3c7c9638a54940382568c9dpng.png' }
  },
  { 
    deviceNo: 1003,
    deviceName: '机加工机床（一号）',
    productionLine: '机加工产线',
    runStatus: 1,
    guardian: { id: 101, name: '李四', avatar: 'https://cube.elemecdn.com/0/88/03b0d39583f48206768a7534e55bcpng.png' }
  },
  { 
    deviceNo: 1004,
    deviceName: '机加工机床（二号）',
    productionLine: '机加工产线',
    runStatus: 2,
    guardian: { id: 103, name: '赵六', avatar: 'https://cube.elemecdn.com/6/94/4d3ea5c0c9446b2scpng.png' }
  }
])

// 筛选后的设备列表（结合搜索+分页）
const filteredDeviceList = computed(() => {
  let list = [...deviceList]
  
  // 1. 关键词筛选（忽略大小写）
  if (searchForm.keyword) {
    const keyword = searchForm.keyword.trim().toLowerCase()
    list = list.filter(item => 
      item.deviceNo.toString().includes(keyword) || 
      item.deviceName.toLowerCase().includes(keyword)
    )
  }
  
  // 2. 运行状态筛选
  if (searchForm.status) {
    list = list.filter(item => item.runStatus === Number(searchForm.status))
  }
  
  // 3. 所属产线筛选
  if (searchForm.productionLine) {
    list = list.filter(item => item.productionLine === searchForm.productionLine)
  }
  
  // 4. 分页处理
  const start = (pagination.pageNum - 1) * pagination.pageSize
  const end = start + pagination.pageSize
  return list.slice(start, end)
})

// 权限判断方法
const hasPermission = (roles) => {
  if (typeof roles === 'string') roles = [roles]
  return roles.includes(currentUser.role)
}

// 状态映射方法（修复：使用批量导入的图标）
const getStatusTagType = (status) => {
  const map = { 1: 'success', 2: 'info', 3: 'danger', 4: 'warning' }
  return map[status] || 'warning'
}

const getStatusText = (status) => {
  const map = { 1: '运行中', 2: '待机', 3: '故障', 4: '停机' }
  return map[status] || '未知'
}

const getStatusIcon = (status) => {
  const map = {
    1: ElementPlusIconsVue.CheckCircle,  // 运行中
    2: ElementPlusIconsVue.Clock,        // 待机
    3: ElementPlusIconsVue.Warning,      // 故障
    4: ElementPlusIconsVue.Stop          // 停机
  }
  return map[status] || ElementPlusIconsVue.Question // 未知状态
}

// 页面跳转方法
const toDeviceDetail = (row) => {
  if (row) { // 防止空行点击
    router.push(`/device/${row.deviceNo}`)
  }
}

const toExceptionTrack = (row) => {
  if (row) {
    router.push(`/device/${row.deviceNo}/exception`)
  }
}

// 搜索/筛选方法（重置页码到第一页）
const handleSearch = () => {
  pagination.pageNum = 1 
}

// 分页回调方法
const handleSizeChange = (val) => {
  pagination.pageSize = val
}

const handleCurrentChange = (val) => {
  pagination.pageNum = val
}

// 刷新数据方法
const refreshData = async () => {
  refreshing.value = true
  tableLoading.value = true
  try {
    // 模拟接口请求延迟（实际项目替换为真实接口调用）
    await new Promise(resolve => setTimeout(resolve, 800))
    ElMessage.success('数据刷新成功')
  } catch (error) {
    ElMessage.error('数据刷新失败，请重试')
  } finally {
    refreshing.value = false
    tableLoading.value = false
  }
}

// 导出Excel方法
const exportExcel = () => {
  ElMessageBox.confirm(
    '确定要导出当前筛选的设备数据吗？',
    '导出确认',
    {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'info'
    }
  ).then(() => {
    // 模拟导出逻辑（实际项目可使用xlsx库实现真实导出）
    ElMessage.success('导出成功，文件正在下载...')
  }).catch(() => {
    ElMessage.info('已取消导出')
  })
}

// 模拟初始加载
onMounted(() => {
  setTimeout(() => {
    loading.value = false
  }, 800)
})
</script>

<style scoped>
/* 全局容器样式 */
.device-list-container {
  padding: 20px;
  background: linear-gradient(180deg, #f5f7fa 0%, #eef2f7 100%);
  min-height: 100vh;
}

/* 头部样式 */
.header-wrapper {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.role-info {
  display: flex;
  align-items: center;
  gap: 8px;
  color: #475569;
  font-size: 14px;
}

.username {
  font-weight: 500;
}

/* 筛选栏样式 */
.filter-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  padding: 12px 16px;
  background: #ffffff;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}

.filter-group {
  display: flex;
  align-items: center;
}

.action-group {
  display: flex;
  align-items: center;
  gap: 8px;
}

/* 批量操作栏样式 */
.batch-opt {
  margin-bottom: 16px;
  display: flex;
  gap: 10px;
}

/* 列表卡片样式 */
.list-card {
  border-radius: 16px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.08);
  overflow: hidden;
  transition: all 0.3s ease;
}

.list-card:hover {
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.12);
}

/* 表格样式 */
.table-row {
  transition: background-color 0.2s ease;
}

.table-row:hover {
  background-color: #f1f5f9 !important;
}

.status-tag {
  transition: all 0.2s ease;
}

.status-tag:hover {
  transform: scale(1.05);
}

/* 告警闪烁样式 */
.blink-tag {
  animation: blink 1s infinite alternate;
}

@keyframes blink {
  from { opacity: 1; }
  to { opacity: 0.6; }
}

/* 按钮hover效果 */
.btn-view {
  transition: all 0.2s ease;
}

.btn-view:hover {
  background-color: #1989fa;
  transform: translateY(-1px);
}

.btn-track {
  transition: all 0.2s ease;
}

.btn-track:hover {
  background-color: #e6a23c;
  transform: translateY(-1px);
}

/* 空状态样式 */
.empty-state {
  padding: 40px 0;
  text-align: center;
}

/* 分页样式 */
.pagination-wrapper {
  margin-top: 20px;
  display: flex;
  justify-content: center;
}

/* 响应式适配（移动端） */
@media (max-width: 768px) {
  .header-wrapper {
    flex-direction: column;
    align-items: flex-start;
    gap: 10px;
  }
  
  .filter-bar {
    flex-direction: column;
    align-items: flex-start;
    gap: 12px;
  }
  
  .filter-group {
    width: 100%;
    flex-wrap: wrap;
    gap: 8px;
  }
  
  .filter-group .el-input,
  .filter-group .el-select {
    width: 100%;
  }
  
  .action-group {
    width: 100%;
    justify-content: flex-end;
  }
  
  .batch-opt {
    flex-wrap: wrap;
  }
}
</style>
