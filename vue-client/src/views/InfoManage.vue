<template>
  <div style="padding: 20px;">
    <!-- 1. 查询表单区域 - 使用Element Plus组件，增加多条件查询 -->
    <el-card shadow="hover" class="search-card">
      <el-form :model="searchForm" inline @submit.prevent="handleSearch">
        <!-- ID查询 -->
        <el-form-item label="用户ID：" prop="id">
          <el-input
            v-model="searchForm.id"
            type="number"
            placeholder="请输入用户ID"
            style="width: 120px;"
            clearable
            @keyup.enter="handleSearch"
          />
        </el-form-item>

        <!-- 用户名查询 -->
        <el-form-item label="用户名：" prop="username">
          <el-input
            v-model="searchForm.username"
            placeholder="请输入用户名"
            style="width: 180px;"
            clearable
            @keyup.enter="handleSearch"
          />
        </el-form-item>

        <!-- 手机号查询 -->
        <el-form-item label="手机号：" prop="phone">
          <el-input
            v-model="searchForm.phone"
            placeholder="请输入手机号"
            style="width: 180px;"
            clearable
            @keyup.enter="handleSearch"
          />
        </el-form-item>

        <!-- 创建时间范围查询 -->
        <el-form-item label="创建时间：">
          <el-date-picker
            v-model="searchForm.createTime"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            format="YYYY-MM-DD"
            value-format="YYYY-MM-DD"
            style="width: 300px;"
          />
        </el-form-item>

        <!-- 操作按钮 -->
        <el-form-item>
          <el-button type="primary" @click="handleSearch" :loading="loading">
            <el-icon><Search /></el-icon> 查询
          </el-button>
          <el-button @click="handleReset">
            <el-icon><Refresh /></el-icon> 重置
          </el-button>
          <el-button type="danger" @click="handleBatchDelete" :disabled="selectedIds.length === 0">
            <el-icon><Delete /></el-icon> 批量删除
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 2. 数据表格区域 - 增加分页、排序、选择、操作列等 -->
    <el-card shadow="hover" style="margin-top: 20px;">
      <!-- 表格 -->
      <el-table
        v-loading="loading"
        :data="tableData"
        border
        stripe
        :default-sort="{ prop: 'id', order: 'ascending' }"
        @selection-change="handleSelectionChange"
        empty-text="暂无匹配的用户数据"
        style="width: 100%;"
      >
        <!-- 多选列 -->
        <el-table-column type="selection" width="55" />
        
        <!-- 序号列 -->
        <el-table-column type="index" label="序号" width="60" align="center" />
        
        <!-- 数据列 - 支持排序 -->
        <el-table-column prop="id" label="ID" width="80" align="center" sortable />
        <el-table-column prop="username" label="用户名" min-width="120" align="center" />
        <el-table-column prop="phone" label="手机号" min-width="140" align="center" />
        <el-table-column prop="createTime" label="创建时间" min-width="180" align="center" sortable />
        <el-table-column prop="status" label="状态" width="100" align="center">
          <template #default="scope">
            <el-tag :type="scope.row.status === 1 ? 'success' : 'danger'">
              {{ scope.row.status === 1 ? '正常' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        
        <!-- 操作列（修复图标绑定方式） -->
        <el-table-column label="操作" width="180" align="center">
          <template #default="scope">
            <el-button
              type="text"
              @click="handleView(scope.row)"
              :icon="View"
            >
              查看
            </el-button>
            <el-button
              type="text"
              @click="handleDelete(scope.row)"
              :icon="Delete"
            >
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页组件 -->
      <el-pagination
        v-model:current-page="pagination.pageNum"
        v-model:page-size="pagination.pageSize"
        :page-sizes="[10, 20, 50, 100]"
        :total="pagination.total"
        layout="total, sizes, prev, pager, next, jumper"
        style="margin-top: 20px; text-align: right;"
        @size-change="handlePageChange"
        @current-change="handlePageChange"
      />
    </el-card>

    <!-- 查看详情弹窗 -->
    <el-dialog
      v-model="viewDialogVisible"
      title="用户详情"
      width="400px"
      destroy-on-close
    >
      <el-descriptions :column="1" border>
        <el-descriptions-item label="用户ID">{{ currentUser.id }}</el-descriptions-item>
        <el-descriptions-item label="用户名">{{ currentUser.username }}</el-descriptions-item>
        <el-descriptions-item label="手机号">{{ currentUser.phone }}</el-descriptions-item>
        <el-descriptions-item label="创建时间">{{ currentUser.createTime }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="currentUser.status === 1 ? 'success' : 'danger'">
            {{ currentUser.status === 1 ? '正常' : '禁用' }}
          </el-tag>
        </el-descriptions-item>
      </el-descriptions>
    </el-dialog>
  </div>
</template>

<script setup>
// ========== 1. 统一导入（删除element-plus/utils的导入） ==========
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Refresh, Delete, View } from '@element-plus/icons-vue'

// ========== 2. 自定义防抖函数（替代element-plus的内部debounce） ==========
/**
 * 防抖函数：多次触发只执行最后一次
 * @param {Function} fn - 要防抖的函数
 * @param {Number} delay - 防抖延迟（毫秒）
 * @returns {Function} 防抖后的函数
 */
const debounce = (fn, delay) => {
  let timer = null // 定时器标识
  return (...args) => {
    // 每次触发时清除之前的定时器
    if (timer) clearTimeout(timer)
    // 重新设置定时器，延迟执行函数
    timer = setTimeout(() => {
      fn.apply(this, args)
    }, delay)
  }
}

// ========== 3. 响应式数据定义 ==========
// 查询表单数据
const searchForm = reactive({
  id: '', // 用户ID
  username: '', // 用户名
  phone: '', // 手机号
  createTime: [] // 创建时间范围 [开始时间, 结束时间]
})

// 表格加载状态
const loading = ref(false)

// 表格数据
const tableData = ref([])

// 分页参数
const pagination = reactive({
  pageNum: 1, // 当前页
  pageSize: 10, // 每页条数
  total: 0 // 总条数
})

// 选中的行ID（批量操作）
const selectedIds = ref([])

// 查看弹窗相关
const viewDialogVisible = ref(false)
const currentUser = ref({})

// ========== 4. 模拟数据源 ==========
const mockDataSource = [
  { id: 1, username: '张三', phone: '13800138000', createTime: '2026-01-01', status: 1 },
  { id: 2, username: '李四', phone: '13900139000', createTime: '2026-01-02', status: 1 },
  { id: 3, username: '王五', phone: '13700137000', createTime: '2026-01-03', status: 0 },
  { id: 4, username: '赵六', phone: '13600136000', createTime: '2026-01-04', status: 1 },
  { id: 5, username: '张三疯', phone: '13500135000', createTime: '2026-01-05', status: 1 },
  { id: 6, username: '李四海', phone: '13400134000', createTime: '2026-01-06', status: 0 },
  { id: 7, username: '王五洲', phone: '13300133000', createTime: '2026-01-07', status: 1 },
  { id: 8, username: '赵六合', phone: '13200132000', createTime: '2026-01-08', status: 1 },
  { id: 9, username: '孙七', phone: '13100131000', createTime: '2026-01-09', status: 0 },
  { id: 10, username: '周八', phone: '13001300000', createTime: '2026-01-10', status: 1 },
  { id: 11, username: '吴九', phone: '12900129000', createTime: '2026-01-11', status: 1 },
  { id: 12, username: '郑十', phone: '12800128000', createTime: '2026-01-12', status: 0 }
]

// ========== 5. 核心业务逻辑 ==========
/**
 * 获取用户列表（使用自定义防抖函数）
 */
const getUserList = debounce(async () => {
  try {
    loading.value = true
    // 模拟接口请求延迟
    await new Promise(resolve => setTimeout(resolve, 500))

    // 多条件筛选数据
    let filteredData = [...mockDataSource]
    // ID筛选
    if (searchForm.id) {
      filteredData = filteredData.filter(item => item.id === Number(searchForm.id))
    }
    // 用户名模糊筛选
    if (searchForm.username) {
      filteredData = filteredData.filter(item => 
        item.username.includes(searchForm.username)
      )
    }
    // 手机号模糊筛选
    if (searchForm.phone) {
      filteredData = filteredData.filter(item => 
        item.phone.includes(searchForm.phone)
      )
    }
    // 创建时间范围筛选
    if (searchForm.createTime && searchForm.createTime.length === 2) {
      const [startTime, endTime] = searchForm.createTime
      filteredData = filteredData.filter(item => 
        item.createTime >= startTime && item.createTime <= endTime
      )
    }

    // 分页处理
    pagination.total = filteredData.length
    const startIndex = (pagination.pageNum - 1) * pagination.pageSize
    const endIndex = startIndex + pagination.pageSize
    tableData.value = filteredData.slice(startIndex, endIndex)

  } catch (error) {
    ElMessage.error('数据加载失败，请重试！')
    console.error('获取用户列表失败：', error)
  } finally {
    loading.value = false
  }
}, 300) // 300ms防抖

/**
 * 处理查询操作
 */
const handleSearch = () => {
  pagination.pageNum = 1 // 重置页码为第一页
  getUserList()
}

/**
 * 重置查询表单
 */
const handleReset = () => {
  // 清空表单
  searchForm.id = ''
  searchForm.username = ''
  searchForm.phone = ''
  searchForm.createTime = []
  // 重置分页
  pagination.pageNum = 1
  pagination.pageSize = 10
  // 重新查询
  getUserList()
}

/**
 * 分页变更处理
 */
const handlePageChange = () => {
  getUserList()
}

/**
 * 表格选择事件
 */
const handleSelectionChange = (val) => {
  selectedIds.value = val.map(item => item.id)
}

/**
 * 查看用户详情
 */
const handleView = (row) => {
  currentUser.value = { ...row }
  viewDialogVisible.value = true
}

/**
 * 删除单条数据
 */
const handleDelete = async (row) => {
  try {
    await ElMessageBox.confirm(
      '确定要删除该用户吗？此操作不可恢复！',
      '删除确认',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    // 模拟接口请求
    await new Promise(resolve => setTimeout(resolve, 300))
    // 更新本地数据
    tableData.value = tableData.value.filter(item => item.id !== row.id)
    pagination.total -= 1
    
    ElMessage.success('删除成功！')
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败，请重试！')
      console.error('删除用户失败：', error)
    }
  }
}

/**
 * 批量删除数据（修复提示文案bug）
 */
const handleBatchDelete = async () => {
  // 先保存选中数量（避免清空后显示0）
  const deleteCount = selectedIds.value.length
  try {
    await ElMessageBox.confirm(
      `确定要删除选中的${deleteCount}条用户数据吗？此操作不可恢复！`,
      '批量删除确认',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    // 模拟接口请求
    await new Promise(resolve => setTimeout(resolve, 300))
    // 更新本地数据
    tableData.value = tableData.value.filter(item => !selectedIds.value.includes(item.id))
    pagination.total -= deleteCount
    selectedIds.value = [] // 清空选中状态
    
    ElMessage.success(`成功删除${deleteCount}条数据！`)
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('批量删除失败，请重试！')
      console.error('批量删除用户失败：', error)
    }
  }
}

// ========== 6. 页面初始化 ==========
onMounted(() => {
  getUserList() // 页面加载时默认查询
})
</script>

<style scoped>
.search-card {
  margin-bottom: 20px;
}

/* 小屏幕适配 */
@media (max-width: 768px) {
  .el-form--inline .el-form-item {
    display: block;
    margin-right: 0;
    margin-bottom: 10px;
  }
}
</style>