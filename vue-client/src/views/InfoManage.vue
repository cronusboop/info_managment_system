<template>
  <div class="device-detail-container">
    <!-- 面包屑+角色+返回 -->
    <div class="header-bar">
      <el-breadcrumb separator="/" class="breadcrumb">
        <el-breadcrumb-item :to="{ path: '/' }">首页</el-breadcrumb-item>
        <el-breadcrumb-item :to="{ path: '/device' }">设备列表</el-breadcrumb-item>
        <el-breadcrumb-item>{{ deviceInfo.deviceName }}</el-breadcrumb-item>
      </el-breadcrumb>
      <div class="header-actions">
        <el-tag type="info"><el-icon><User /></el-icon>{{ currentUser.roleName }}</el-tag>
        <el-button 
          type="default" 
          size="small"
          @click="refreshDeviceData"
          :loading="refreshing"
          class="ml-2"
        >
          <el-icon><Refresh /></el-icon>刷新数据
        </el-button>
        <el-button 
          v-if="hasPermission(['admin', 'operator'])"
          type="primary" 
          size="small"
          class="ml-2"
          @click="openEditParamDialog"
        >
          <el-icon><Edit /></el-icon>编辑参数
        </el-button>
        <el-button 
          type="primary" 
          size="small"
          @click="goBack"
        >
          <el-icon><ArrowLeft /></el-icon>返回
        </el-button>
      </div>
    </div>

    <!-- 加载状态 -->
    <el-skeleton :loading="loading" :rows="8" animated v-if="loading" class="skeleton-wrap"></el-skeleton>

    <div v-else class="content-wrapper">
      <!-- 维保提醒模块 -->
      <div v-if="deviceInfo.maintainCycle" class="maintain-alert" :class="getMaintainAlertClass()">
        <el-icon class="mr-1"><component :is="getMaintainAlertIcon()" /></el-icon>
        {{ getMaintainAlertText() }}
        <el-button 
          v-if="hasPermission('admin')" 
          size="mini" 
          type="primary" 
          text
          @click="toMaintainRecord"
        >
          维保记录
        </el-button>
      </div>

      <!-- 1. 设备基本信息+扩展监测数据 -->
      <el-card class="info-card" shadow="hover">
        <div class="info-header">
          <el-icon size="28"><Device /></el-icon>
          <span class="info-title">设备核心监测数据</span>
          <el-tag 
            v-if="deviceInfo.runStatus === 3" 
            type="danger" 
            class="status-badge"
          >
            <el-icon><Warning /></el-icon>异常告警中
          </el-tag>
        </div>
        <el-descriptions :column="3" border class="info-descriptions" size="large">
          <!-- 基础信息 -->
          <el-descriptions-item label="设备编号" span="1">{{ deviceInfo.deviceNo }}</el-descriptions-item>
          <el-descriptions-item label="设备名称" span="1">{{ deviceInfo.deviceName }}</el-descriptions-item>
          <el-descriptions-item label="所属产线" span="1">{{ deviceInfo.productionLine }}</el-descriptions-item>
          
          <!-- 运行状态 -->
          <el-descriptions-item label="运行状态" span="1">
            <el-tag 
              :type="getStatusTagType(deviceInfo.runStatus)"
              effect="dark"
              class="status-tag"
            >
              <el-icon><component :is="getStatusIcon(deviceInfo.runStatus)" /></el-icon>
              {{ getStatusText(deviceInfo.runStatus) }}
            </el-tag>
          </el-descriptions-item>
          
          <!-- 新增监测维度 -->
          <el-descriptions-item label="实时电压" span="1">{{ deviceInfo.realTimeVoltage }}V</el-descriptions-item>
          <el-descriptions-item label="实时电流" span="1">{{ deviceInfo.realTimeCurrent }}A</el-descriptions-item>
          <el-descriptions-item label="实时温度" span="1">{{ deviceInfo.realTimeTemp }}℃</el-descriptions-item>
          <el-descriptions-item label="实时转速" span="1">{{ deviceInfo.realTimeSpeed }}rpm</el-descriptions-item>
          <el-descriptions-item label="振动值" span="1">{{ deviceInfo.vibrationValue }}mm/s</el-descriptions-item>
          <el-descriptions-item label="瞬时能耗" span="1">{{ deviceInfo.realTimePower }}kW·h</el-descriptions-item>
          <el-descriptions-item label="累计运行时长" span="1">{{ deviceInfo.runDuration }}h</el-descriptions-item>
          <el-descriptions-item label="累计产量" span="1">{{ deviceInfo.productCount }}件</el-descriptions-item>
          <el-descriptions-item label="运行效率" span="1">{{ deviceInfo.runEfficiency }}%</el-descriptions-item>
          <el-descriptions-item label="最后报警时间" span="1">{{ deviceInfo.lastAlarmTime || '无报警记录' }}</el-descriptions-item>
          <el-descriptions-item label="数据更新时间" span="1">{{ deviceInfo.monitorTime }}</el-descriptions-item>
          <el-descriptions-item label="维保周期" span="1">{{ deviceInfo.maintainCycle }}天</el-descriptions-item>
        </el-descriptions>
      </el-card>

      <!-- 2. 人员监测模块 -->
      <el-card class="person-card" shadow="hover" v-if="hasPermission(['admin', 'operator', 'viewer'])">
        <div class="info-header">
          <el-icon size="28"><User /></el-icon>
          <span class="info-title">人员监测与操作记录</span>
        </div>
        <el-row :gutter="20">
          <!-- 值守人员 -->
          <el-col :xs="24" :md="8">
            <div class="guardian-card">
              <el-avatar :src="deviceInfo.guardian.avatar" size="60" class="guardian-avatar" />
              <div class="guardian-info">
                <h4>{{ deviceInfo.guardian.name }}</h4>
                <p class="role">{{ deviceInfo.guardian.role }}</p>
                <el-tag :type="deviceInfo.guardian.onDuty ? 'success' : 'danger'">
                  {{ deviceInfo.guardian.onDuty ? '在岗' : '离岗' }}
                </el-tag>
              </div>
              <el-button 
                v-if="hasPermission('admin')"
                type="text" 
                @click="openChangeGuardianDialog"
                class="edit-guardian-btn"
              >
                <el-icon><Edit /></el-icon>更换
              </el-button>
            </div>
          </el-col>
          
          <!-- 操作记录 -->
          <el-col :xs="24" :md="16">
            <el-table :data="deviceInfo.operationLogs" border size="small" max-height="200" v-loading="logLoading">
              <el-table-column prop="operateTime" label="操作时间" width="180" />
              <el-table-column prop="operator" label="操作人" width="120" />
              <el-table-column prop="operation" label="操作内容" />
              <el-table-column prop="result" label="操作结果" width="100">
                <template #default="scope">
                  <el-tag :type="scope.row.result ? 'success' : 'danger'">
                    {{ scope.row.result ? '成功' : '失败' }}
                  </el-tag>
                </template>
              </el-table-column>
            </el-table>
          </el-col>
        </el-row>
      </el-card>

      <!-- 3. 多维度可视化图表区 -->
      <el-row :gutter="20" class="chart-row">
        <!-- 温度/转速趋势（原有）+ 振动趋势 -->
        <el-col :xs="24" :lg="12">
          <el-card class="chart-card" shadow="hover">
            <div class="chart-title">
              <el-icon><LineChart /></el-icon>
              <span>温度/转速/振动 24小时趋势</span>
            </div>
            <div id="trendChart" class="chart-container" @click="showChartDetail('trend')"></div>
          </el-card>
        </el-col>
        
        <!-- 能耗柱状图 -->
        <el-col :xs="24" :lg="12">
          <el-card class="chart-card" shadow="hover">
            <div class="chart-title">
              <el-icon><DataAnalysis /></el-icon>
              <span>24小时能耗趋势</span>
            </div>
            <div id="powerChart" class="chart-container" @click="showChartDetail('power')"></div>
          </el-card>
        </el-col>
        
        <!-- 设备状态占比饼图 -->
        <el-col :xs="24" :lg="12">
          <el-card class="chart-card" shadow="hover">
            <div class="chart-title">
              <el-icon><PieChart /></el-icon>
              <span>近7天设备状态占比</span>
            </div>
            <div id="statusPieChart" class="chart-container" @click="showChartDetail('status')"></div>
          </el-card>
        </el-col>
        
        <!-- 异常频次柱状图 -->
        <el-col :xs="24" :lg="12">
          <el-card class="chart-card" shadow="hover">
            <div class="chart-title">
              <el-icon><Warning /></el-icon>
              <span>近30天异常类型频次</span>
            </div>
            <div id="exceptionChart" class="chart-container" @click="showChartDetail('exception')"></div>
          </el-card>
        </el-col>
      </el-row>

      <!-- 4. 异常追查模块 -->
      <el-card class="exception-card" shadow="hover" v-if="hasPermission(['admin', 'operator'])">
        <div class="info-header">
          <el-icon size="28"><Search /></el-icon>
          <span class="info-title">异常追查与处理</span>
          <el-button 
            v-if="hasPermission('admin')"
            type="primary" 
            size="small"
            @click="openAddExceptionDialog"
          >
            <el-icon><Plus /></el-icon>新增异常记录
          </el-button>
        </div>
        
        <!-- 异常筛选 -->
        <div class="exception-filter">
          <el-select v-model="exceptionFilter.type" placeholder="异常类型" size="small" style="width: 150px; margin-right: 10px;">
            <el-option label="全部" value="" />
            <el-option label="温度异常" value="temp" />
            <el-option label="转速异常" value="speed" />
            <el-option label="振动异常" value="vibration" />
            <el-option label="电气故障" value="electric" />
          </el-select>
          <el-date-picker v-model="exceptionFilter.date" type="daterange" range-separator="至" start-placeholder="开始日期" end-placeholder="结束日期" size="small" />
          <el-button size="small" type="primary" @click="filterException" class="ml-2">筛选</el-button>
          <el-button size="small" type="default" @click="resetExceptionFilter" class="ml-1">重置</el-button>
        </div>
        
        <!-- 异常列表 -->
        <el-table :data="filteredExceptionRecords" border size="small" @row-click="viewExceptionDetail" v-loading="exceptionLoading">
          <el-table-column prop="exceptionTime" label="异常时间" width="180" />
          <el-table-column prop="exceptionType" label="异常类型" width="120" />
          <el-table-column prop="exceptionDesc" label="异常描述" />
          <el-table-column prop="handler" label="处理人" width="100" />
          <el-table-column prop="handleStatus" label="处理状态" width="120">
            <template #default="scope">
              <el-tag :type="scope.row.handleStatus === '已处理' ? 'success' : 'danger'">
                {{ scope.row.handleStatus }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="100">
            <template #default="scope">
              <el-button 
                type="text" 
                @click.stop="handleException(scope.row)"
                v-if="scope.row.handleStatus === '未处理' && hasPermission(['admin', 'operator'])"
                class="handle-btn"
              >
                <el-icon><Edit /></el-icon>处理
              </el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-card>
    </div>
  </div>

  <!-- 编辑参数弹窗 -->
  <el-dialog 
    v-model="editParamDialogVisible" 
    title="编辑设备参数" 
    width="600px"
    center
    draggable
    destroy-on-close
  >
    <el-form :model="editParamForm" label-width="100px" :rules="editParamRules" ref="editParamFormRef">
      <el-form-item label="实时电压" prop="realTimeVoltage">
        <el-input v-model="editParamForm.realTimeVoltage" suffix="V" type="number" step="0.1" />
      </el-form-item>
      <el-form-item label="实时电流" prop="realTimeCurrent">
        <el-input v-model="editParamForm.realTimeCurrent" suffix="A" type="number" step="0.1" />
      </el-form-item>
      <el-form-item label="实时温度" prop="realTimeTemp">
        <el-input v-model="editParamForm.realTimeTemp" suffix="℃" type="number" step="0.1" />
      </el-form-item>
      <el-form-item label="实时转速" prop="realTimeSpeed">
        <el-input v-model="editParamForm.realTimeSpeed" suffix="rpm" type="number" />
      </el-form-item>
      <el-form-item label="维保周期" prop="maintainCycle">
        <el-input v-model="editParamForm.maintainCycle" suffix="天" type="number" min="1" />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="editParamDialogVisible = false">取消</el-button>
      <el-button type="primary" @click="saveParamEdit">保存</el-button>
    </template>
  </el-dialog>

  <!-- 更换值守人员弹窗 -->
  <el-dialog 
    v-model="changeGuardianDialogVisible" 
    title="更换值守人员" 
    width="400px"
    center
    draggable
    destroy-on-close
  >
    <el-form :model="guardianForm" label-width="80px" :rules="guardianRules" ref="guardianFormRef">
      <el-form-item label="选择人员" prop="guardianId">
        <el-select v-model="guardianForm.guardianId" placeholder="请选择值守人员">
          <el-option label="李四（操作员）" value="101" />
          <el-option label="王五（操作员）" value="102" />
          <el-option label="赵六（查看员）" value="103" />
        </el-select>
      </el-form-item>
      <el-form-item label="备注" prop="remark">
        <el-input v-model="guardianForm.remark" type="textarea" rows="3" placeholder="请输入更换原因（选填）" />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="changeGuardianDialogVisible = false">取消</el-button>
      <el-button type="primary" @click="saveGuardianChange">确认更换</el-button>
    </template>
  </el-dialog>

  <!-- 新增异常记录弹窗 -->
  <el-dialog 
    v-model="addExceptionDialogVisible" 
    title="新增异常记录" 
    width="500px"
    center
    draggable
    destroy-on-close
  >
    <el-form :model="exceptionForm" label-width="100px" :rules="exceptionRules" ref="exceptionFormRef">
      <el-form-item label="异常类型" prop="exceptionType">
        <el-select v-model="exceptionForm.exceptionType" placeholder="请选择异常类型">
          <el-option label="温度异常" value="温度异常" />
          <el-option label="转速异常" value="转速异常" />
          <el-option label="振动异常" value="振动异常" />
          <el-option label="电气故障" value="电气故障" />
          <el-option label="其他异常" value="其他异常" />
        </el-select>
      </el-form-item>
      <el-form-item label="异常时间" prop="exceptionTime">
        <el-date-picker v-model="exceptionForm.exceptionTime" type="datetime" placeholder="请选择异常时间" style="width: 100%;" />
      </el-form-item>
      <el-form-item label="异常描述" prop="exceptionDesc">
        <el-input v-model="exceptionForm.exceptionDesc" type="textarea" rows="4" placeholder="请详细描述异常情况" />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="addExceptionDialogVisible = false">取消</el-button>
      <el-button type="primary" @click="saveExceptionRecord">提交</el-button>
    </template>
  </el-dialog>

  <!-- 图表详情弹窗 -->
  <el-dialog 
    v-model="chartDetailDialogVisible" 
    :title="chartDetailTitle" 
    width="80%"
    top="5vh"
    destroy-on-close
  >
    <div id="chartDetailContainer" class="chart-detail-container"></div>
  </el-dialog>
</template>

<script setup>
import { ref, reactive, onMounted, onUnmounted, nextTick, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import * as echarts from 'echarts'

// 1. 基础变量
const route = useRoute()
const router = useRouter()
const loading = ref(true)
const refreshing = ref(false)
const logLoading = ref(false)
const exceptionLoading = ref(false)
const deviceInfo = reactive({})
const exceptionFilter = reactive({ type: '', date: [] })

// 表单Ref
const editParamFormRef = ref()
const guardianFormRef = ref()
const exceptionFormRef = ref()

// 弹窗控制
const editParamDialogVisible = ref(false)
const changeGuardianDialogVisible = ref(false)
const addExceptionDialogVisible = ref(false)
const chartDetailDialogVisible = ref(false)
const chartDetailTitle = ref('')

// 图表实例（多图表管理）
let trendChart = null
let powerChart = null
let statusPieChart = null
let exceptionChart = null
let chartDetailInstance = null

// 保存resize事件处理函数引用（用于正确移除监听）
const resizeHandlers = {
  trend: null,
  power: null,
  status: null,
  exception: null,
  detail: null
}

// 2. 权限与用户模拟
const currentUser = reactive({
  id: 1,
  name: '张三',
  role: 'admin', // admin/operator/viewer
  roleName: '管理员'
})
const hasPermission = (roles) => {
  if (typeof roles === 'string') roles = [roles]
  return roles.includes(currentUser.role)
}

// 3. 表单数据与校验规则
// 编辑参数表单
const editParamForm = reactive({
  realTimeVoltage: '',
  realTimeCurrent: '',
  realTimeTemp: '',
  realTimeSpeed: '',
  maintainCycle: ''
})
const editParamRules = reactive({
  realTimeVoltage: [{ required: true, message: '请输入实时电压', trigger: 'blur' }],
  realTimeCurrent: [{ required: true, message: '请输入实时电流', trigger: 'blur' }],
  realTimeTemp: [{ required: true, message: '请输入实时温度', trigger: 'blur' }],
  realTimeSpeed: [{ required: true, message: '请输入实时转速', trigger: 'blur' }],
  maintainCycle: [{ required: true, message: '请输入维保周期', trigger: 'blur' }]
})

// 更换值守人员表单
const guardianForm = reactive({
  guardianId: '',
  remark: ''
})
const guardianRules = reactive({
  guardianId: [{ required: true, message: '请选择值守人员', trigger: 'change' }]
})

// 新增异常记录表单
const exceptionForm = reactive({
  exceptionType: '',
  exceptionTime: '',
  exceptionDesc: ''
})
const exceptionRules = reactive({
  exceptionType: [{ required: true, message: '请选择异常类型', trigger: 'change' }],
  exceptionTime: [{ required: true, message: '请选择异常时间', trigger: 'change' }],
  exceptionDesc: [{ required: true, message: '请输入异常描述', trigger: 'blur' }]
})

// 4. 模拟扩展数据（新增监测+人员+异常）
const mockDeviceData = [
  { 
    deviceNo: 1001,
    deviceName: '旋压机床',
    productionLine: '成型产线',
    runStatus: 1,
    realTimeTemp: 58.5,
    realTimeSpeed: 1200,
    realTimeVoltage: 380.2, // 新增
    realTimeCurrent: 18.5,  // 新增
    vibrationValue: 2.3,    // 新增
    realTimePower: 7.2,     // 新增
    runDuration: 156.8,
    productCount: 980,
    runEfficiency: 92.5,    // 新增
    maintainCycle: 30,      // 新增
    lastAlarmTime: '',
    monitorTime: '2026-01-22 09:15:30',
    // 人员监测
    guardian: {
      id: 101,
      name: '李四',
      role: '操作员',
      avatar: 'https://cube.elemecdn.com/0/88/03b0d39583f48206768a7534e55bc.png',
      onDuty: true
    },
    operationLogs: [ // 操作记录
      { operateTime: '2026-01-22 08:00:00', operator: '李四', operation: '开机自检', result: true },
      { operateTime: '2026-01-22 08:10:00', operator: '李四', operation: '参数调整（转速+50rpm）', result: true },
      { operateTime: '2026-01-21 18:00:00', operator: '王五', operation: '日常维保', result: true }
    ],
    // 异常记录
    exceptionRecords: [
      { exceptionTime: '2026-01-20 14:30:00', exceptionType: '温度异常', exceptionDesc: '温度瞬时升至75℃，触发预警', handler: '李四', handleStatus: '已处理' },
      { exceptionTime: '2026-01-18 09:15:00', exceptionType: '振动异常', exceptionDesc: '振动值超过3mm/s，停机检查', handler: '张三', handleStatus: '已处理' }
    ]
  },
  { 
    deviceNo: 1002,
    deviceName: '大型焊接机床',
    productionLine: '焊接产线',
    runStatus: 3,
    realTimeTemp: 85.2,
    realTimeSpeed: 0,
    realTimeVoltage: 378.5,
    realTimeCurrent: 25.8,
    vibrationValue: 4.8,
    realTimePower: 0,
    runDuration: 89.5,
    productCount: 450,
    runEfficiency: 65.2,
    maintainCycle: 20,
    lastAlarmTime: '2026-01-22 10:05:12',
    monitorTime: '2026-01-22 10:10:25',
    guardian: {
      id: 102,
      name: '王五',
      role: '操作员',
      avatar: 'https://cube.elemecdn.com/9/c2/f0ee8a3c7c9638a54940382568c9d.png',
      onDuty: true
    },
    operationLogs: [
      { operateTime: '2026-01-22 09:50:00', operator: '王五', operation: '开机运行', result: false },
      { operateTime: '2026-01-22 10:00:00', operator: '王五', operation: '故障上报', result: true }
    ],
    exceptionRecords: [
      { exceptionTime: '2026-01-22 10:05:00', exceptionType: '电气故障', exceptionDesc: '主电路短路，设备停机', handler: '', handleStatus: '未处理' },
      { exceptionTime: '2026-01-21 16:20:00', exceptionType: '温度异常', exceptionDesc: '焊接头温度过高', handler: '王五', handleStatus: '已处理' }
    ]
  },
  { 
    deviceNo: 1003,
    deviceName: '机加工机床（一号）',
    productionLine: '机加工产线',
    runStatus: 1,
    realTimeTemp: 42.3,
    realTimeSpeed: 2800,
    realTimeVoltage: 381.1,
    realTimeCurrent: 15.2,
    vibrationValue: 1.8,
    realTimePower: 5.8,
    runDuration: 189.2,
    productCount: 1250,
    runEfficiency: 95.8,
    maintainCycle: 30,
    lastAlarmTime: '',
    monitorTime: '2026-01-22 08:30:18',
    guardian: {
      id: 101,
      name: '李四',
      role: '操作员',
      avatar: 'https://cube.elemecdn.com/0/88/03b0d39583f48206768a7534e55bc.png',
      onDuty: false
    },
    operationLogs: [
      { operateTime: '2026-01-22 07:30:00', operator: '李四', operation: '开机', result: true },
      { operateTime: '2026-01-22 08:00:00', operator: '李四', operation: '效率优化', result: true }
    ],
    exceptionRecords: []
  },
  { 
    deviceNo: 1004,
    deviceName: '机加工机床（二号）',
    productionLine: '机加工产线',
    runStatus: 2,
    realTimeTemp: 35.1,
    realTimeSpeed: 0,
    realTimeVoltage: 380.0,
    realTimeCurrent: 5.1,
    vibrationValue: 0.5,
    realTimePower: 1.2,
    runDuration: 105.6,
    productCount: 780,
    runEfficiency: 88.6,
    maintainCycle: 30,
    lastAlarmTime: '',
    monitorTime: '2026-01-22 07:45:08',
    guardian: {
      id: 103,
      name: '赵六',
      role: '查看员',
      avatar: 'https://cube.elemecdn.com/6/94/4d3ea5c0c9446b28c.png',
      onDuty: true
    },
    operationLogs: [
      { operateTime: '2026-01-22 07:40:00', operator: '赵六', operation: '待机设置', result: true }
    ],
    exceptionRecords: []
  }
]

// 筛选后的异常记录
const filteredExceptionRecords = computed(() => {
  let list = [...(deviceInfo.exceptionRecords || [])]
  
  // 异常类型筛选
  if (exceptionFilter.type) {
    const typeMap = {
      temp: '温度异常',
      speed: '转速异常',
      vibration: '振动异常',
      electric: '电气故障'
    }
    const targetType = typeMap[exceptionFilter.type] || ''
    if (targetType) {
      list = list.filter(item => item.exceptionType === targetType)
    }
  }
  
  // 日期范围筛选
  if (exceptionFilter.date && exceptionFilter.date.length === 2) {
    const [start, end] = exceptionFilter.date
    list = list.filter(item => {
      const time = new Date(item.exceptionTime).getTime()
      return time >= new Date(start).getTime() && time <= new Date(end).getTime()
    })
  }
  
  return list
})

// 5. 状态映射（返回图标名称字符串，适配全局注册）
const getStatusTagType = (status) => {
  const map = { 1: 'success', 2: 'info', 3: 'danger', 4: 'warning' }
  return map[status] || 'warning'
}
const getStatusText = (status) => {
  const map = { 1: '运行中', 2: '待机', 3: '故障', 4: '停机' }
  return map[status] || '未知'
}
const getStatusIcon = (status) => {
  // 返回图标组件名称字符串（全局注册后可直接使用）
  const map = {
    1: 'CheckCircle',      // 运行中
    2: 'Clock',            // 待机
    3: 'Warning',          // 故障
    4: 'Stop'              // 停机
  }
  return map[status] || 'QuestionFilled'
}

// 6. 维保提醒相关方法
const getMaintainAlertClass = () => {
  // 模拟距离下次维保天数（实际从后台获取）
  const daysToMaintain = Math.ceil(Math.random() * 10)
  if (daysToMaintain <= 3) return 'maintain-alert-danger'
  if (daysToMaintain <= 7) return 'maintain-alert-warning'
  return 'maintain-alert-info'
}

const getMaintainAlertIcon = () => {
  const cls = getMaintainAlertClass()
  if (cls === 'maintain-alert-danger') return 'Warning'
  if (cls === 'maintain-alert-warning') return 'Bell'
  return 'InfoFilled'
}

const getMaintainAlertText = () => {
  const daysToMaintain = Math.ceil(Math.random() * 10)
  if (daysToMaintain <= 3) return `⚠️ 距离下次维保仅剩${daysToMaintain}天，请尽快安排！`
  if (daysToMaintain <= 7) return `🔔 距离下次维保还有${daysToMaintain}天，请提前准备`
  return `ℹ️ 距离下次维保还有${daysToMaintain}天`
}

const toMaintainRecord = () => {
  ElMessage.info('跳转至维保记录页面（功能待实现）')
}

// 7. 图表相关方法
// 初始化温度/转速/振动趋势图
const initTrendChart = () => {
  const chartDom = document.getElementById('trendChart')
  if (!chartDom) return
  
  trendChart = echarts.init(chartDom)
  const hours = Array.from({ length: 24 }, (_, i) => `${i}:00`)
  // 模拟趋势数据
  let tempData = []
  let speedData = []
  let vibrationData = []
  
  if (deviceInfo.runStatus === 1) { // 运行中
    tempData = hours.map(() => (Math.random() * 20 + deviceInfo.realTimeTemp - 10).toFixed(1))
    speedData = hours.map(() => Math.floor(Math.random() * 500 + deviceInfo.realTimeSpeed - 250))
    vibrationData = hours.map(() => (Math.random() * 1 + deviceInfo.vibrationValue - 0.5).toFixed(1))
  } else if (deviceInfo.runStatus === 2 || deviceInfo.runStatus === 4) { // 待机/停机
    tempData = hours.map(() => (Math.random() * 5 + 25).toFixed(1))
    speedData = hours.map(() => 0)
    vibrationData = hours.map(() => (Math.random() * 0.5).toFixed(1))
  } else { // 故障
    tempData = hours.map(() => (Math.random() * 30 + deviceInfo.realTimeTemp - 15).toFixed(1))
    speedData = hours.map(() => 0)
    vibrationData = hours.map(() => (Math.random() * 2 + deviceInfo.vibrationValue - 1).toFixed(1))
  }

  const option = {
    title: { text: `${deviceInfo.deviceName} 24小时核心指标趋势`, left: 'center' },
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    legend: { data: ['温度(℃)', '转速(rpm)', '振动值(mm/s)'], top: 30 },
    grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
    xAxis: { type: 'category', boundaryGap: false, data: hours },
    yAxis: [
      { type: 'value', name: '温度(℃)', min: 0, max: 100 },
      { type: 'value', name: '转速(rpm)', min: 0, max: 4000, position: 'right' },
      { type: 'value', name: '振动值', min: 0, max: 10, position: 'right', offset: 80 }
    ],
    series: [
      { name: '温度(℃)', type: 'line', smooth: true, data: tempData, itemStyle: { color: '#f56c6c' } },
      { name: '转速(rpm)', type: 'line', smooth: true, yAxisIndex: 1, data: speedData, itemStyle: { color: '#409eff' } },
      { name: '振动值(mm/s)', type: 'line', smooth: true, yAxisIndex: 2, data: vibrationData, itemStyle: { color: '#67c23a' } }
    ],
    animationDuration: 1000,
    animationEasing: 'cubicOut'
  }
  trendChart.setOption(option)
  // 保存resize处理函数引用
  resizeHandlers.trend = () => trendChart.resize()
  window.addEventListener('resize', resizeHandlers.trend)
}

// 初始化能耗柱状图
const initPowerChart = () => {
  const chartDom = document.getElementById('powerChart')
  if (!chartDom) return
  
  powerChart = echarts.init(chartDom)
  const hours = Array.from({ length: 24 }, (_, i) => `${i}:00`)
  const powerData = deviceInfo.runStatus === 1 
    ? hours.map(() => (Math.random() * 3 + deviceInfo.realTimePower - 1.5).toFixed(1))
    : hours.map(() => (Math.random() * 0.5).toFixed(1))

  const option = {
    title: { text: `${deviceInfo.deviceName} 24小时能耗趋势`, left: 'center' },
    tooltip: { trigger: 'axis', formatter: '{b}：{c} kW·h' },
    grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
    xAxis: { type: 'category', data: hours },
    yAxis: { type: 'value', name: '能耗(kW·h)', min: 0 },
    series: [{
      name: '能耗',
      type: 'bar',
      data: powerData,
      itemStyle: { 
        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: '#409eff' },
          { offset: 1, color: '#66b1ff' }
        ]) 
      },
      emphasis: { itemStyle: { color: '#1989fa' } }
    }],
    animationDuration: 1000
  }
  powerChart.setOption(option)
  // 保存resize处理函数引用
  resizeHandlers.power = () => powerChart.resize()
  window.addEventListener('resize', resizeHandlers.power)
}

// 初始化设备状态占比饼图
const initStatusPieChart = () => {
  const chartDom = document.getElementById('statusPieChart')
  if (!chartDom) return
  
  statusPieChart = echarts.init(chartDom)
  // 模拟近7天状态占比
  const statusData = [
    { value: deviceInfo.runStatus === 1 ? 60 : 40, name: '运行中' },
    { value: deviceInfo.runStatus === 2 ? 25 : 15, name: '待机' },
    { value: deviceInfo.runStatus === 3 ? 10 : 5, name: '故障' },
    { value: deviceInfo.runStatus === 4 ? 5 : 20, name: '停机' }
  ]

  const option = {
    title: { text: `${deviceInfo.deviceName} 近7天状态占比`, left: 'center' },
    tooltip: { trigger: 'item', formatter: '{a} <br/>{b}: {c}% ({d}%)' },
    legend: { orient: 'vertical', left: 10, top: 20, data: ['运行中', '待机', '故障', '停机'] },
    series: [{
      name: '状态占比',
      type: 'pie',
      radius: ['40%', '70%'],
      data: statusData,
      label: { show: true, formatter: '{b}: {d}%' },
      itemStyle: {
        color: (params) => {
          const colorList = ['#67c23a', '#409eff', '#f56c6c', '#e6a23c']
          return colorList[params.dataIndex]
        }
      },
      animationDuration: 1000
    }]
  }
  statusPieChart.setOption(option)
  // 保存resize处理函数引用
  resizeHandlers.status = () => statusPieChart.resize()
  window.addEventListener('resize', resizeHandlers.status)
}

// 初始化异常频次柱状图
const initExceptionChart = () => {
  const chartDom = document.getElementById('exceptionChart')
  if (!chartDom) return
  
  exceptionChart = echarts.init(chartDom)
  // 模拟近30天异常类型频次
  const exceptionType = ['温度异常', '转速异常', '振动异常', '电气故障', '其他']
  const exceptionCount = [3, 1, 2, 1, 0]

  const option = {
    title: { text: `${deviceInfo.deviceName} 近30天异常类型频次`, left: 'center' },
    tooltip: { trigger: 'axis', formatter: '{b}：{c} 次' },
    grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
    xAxis: { type: 'category', data: exceptionType },
    yAxis: { type: 'value', name: '频次(次)', min: 0 },
    series: [{
      name: '异常频次',
      type: 'bar',
      data: exceptionCount,
      itemStyle: { 
        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: '#f56c6c' },
          { offset: 1, color: '#f88585' }
        ]) 
      },
      emphasis: { itemStyle: { color: '#e64949' } }
    }],
    animationDuration: 1000
  }
  exceptionChart.setOption(option)
  // 保存resize处理函数引用
  resizeHandlers.exception = () => exceptionChart.resize()
  window.addEventListener('resize', resizeHandlers.exception)
}

// 图表详情弹窗初始化
const initChartDetail = (type) => {
  const chartDom = document.getElementById('chartDetailContainer')
  if (!chartDom) return
  
  chartDetailInstance = echarts.init(chartDom)
  let option = {}
  
  switch (type) {
    case 'trend':
      option = {
        ...trendChart.getOption(),
        title: { ...trendChart.getOption().title, text: `${deviceInfo.deviceName} 72小时核心指标趋势` },
        xAxis: { ...trendChart.getOption().xAxis[0], data: Array.from({ length: 72 }, (_, i) => `${i}:00`) }
      }
      break
    case 'power':
      option = {
        ...powerChart.getOption(),
        title: { ...powerChart.getOption().title, text: `${deviceInfo.deviceName} 7天能耗趋势` },
        xAxis: { ...powerChart.getOption().xAxis[0], data: ['1日', '2日', '3日', '4日', '5日', '6日', '7日'] }
      }
      break
    case 'status':
      option = {
        ...statusPieChart.getOption(),
        title: { ...statusPieChart.getOption().title, text: `${deviceInfo.deviceName} 近30天状态占比` }
      }
      break
    case 'exception':
      option = {
        ...exceptionChart.getOption(),
        title: { ...exceptionChart.getOption().title, text: `${deviceInfo.deviceName} 近90天异常类型频次` }
      }
      break
  }
  
  chartDetailInstance.setOption(option)
  // 保存resize处理函数引用
  resizeHandlers.detail = () => chartDetailInstance?.resize()
  window.addEventListener('resize', resizeHandlers.detail)
}

// 显示图表详情
const showChartDetail = (type) => {
  const titleMap = {
    trend: `${deviceInfo.deviceName} 核心指标趋势详情`,
    power: `${deviceInfo.deviceName} 能耗趋势详情`,
    status: `${deviceInfo.deviceName} 状态占比详情`,
    exception: `${deviceInfo.deviceName} 异常频次详情`
  }
  chartDetailTitle.value = titleMap[type]
  chartDetailDialogVisible.value = true
  
  nextTick(() => {
    initChartDetail(type)
  })
}

// 8. 核心业务方法
// 获取设备详情
const getDeviceDetail = async () => {
  const deviceNo = Number(route.params.deviceNo)
  const device = mockDeviceData.find(item => item.deviceNo === deviceNo)
  if (device) {
    Object.assign(deviceInfo, device)
    // 初始化表单默认值
    editParamForm.realTimeVoltage = device.realTimeVoltage
    editParamForm.realTimeCurrent = device.realTimeCurrent
    editParamForm.realTimeTemp = device.realTimeTemp
    editParamForm.realTimeSpeed = device.realTimeSpeed
    editParamForm.maintainCycle = device.maintainCycle
    
    await nextTick()
    // 初始化所有图表
    initTrendChart()
    initPowerChart()
    initStatusPieChart()
    initExceptionChart()
    loading.value = false
  } else {
    ElMessage.error('设备不存在！')
    router.push('/device')
  }
}

// 刷新设备数据
const refreshDeviceData = async () => {
  refreshing.value = true
  try {
    await new Promise(resolve => setTimeout(resolve, 800))
    getDeviceDetail()
    ElMessage.success('数据刷新成功')
  } catch (error) {
    ElMessage.error('数据刷新失败')
  } finally {
    refreshing.value = false
  }
}

// 返回列表
const goBack = () => router.push('/device')

// 异常处理相关方法
const viewExceptionDetail = (row) => {
  ElMessageBox.alert(`
    <div style="text-align: left;">
      <p><strong>异常时间：</strong>${row.exceptionTime}</p>
      <p><strong>异常类型：</strong>${row.exceptionType}</p>
      <p><strong>异常描述：</strong>${row.exceptionDesc}</p>
      <p><strong>处理人：</strong>${row.handler || '未分配'}</p>
      <p><strong>处理状态：</strong>${row.handleStatus}</p>
      ${row.handleResult ? `<p><strong>处理结果：</strong>${row.handleResult}</p>` : ''}
    </div>
  `, `异常详情 - ${row.exceptionType}`, {
    dangerouslyUseHTMLString: true,
    confirmButtonText: '关闭'
  })
}

const handleException = (row) => {
  ElMessageBox.prompt('请输入处理结果', `处理异常 - ${row.exceptionType}`, {
    confirmButtonText: '确认',
    cancelButtonText: '取消',
    inputPlaceholder: '如：已更换传感器，设备恢复正常'
  }).then(({ value }) => {
    row.handleStatus = '已处理'
    row.handler = currentUser.name
    row.handleResult = value
    ElMessage.success('异常处理完成！')
  })
}

// 异常筛选
const filterException = () => {
  exceptionLoading.value = true
  setTimeout(() => {
    exceptionLoading.value = false
    ElMessage.success('筛选完成')
  }, 300)
}

// 重置异常筛选
const resetExceptionFilter = () => {
  exceptionFilter.type = ''
  exceptionFilter.date = []
}

// 9. 弹窗相关方法
// 打开编辑参数弹窗
const openEditParamDialog = () => {
  editParamDialogVisible.value = true
}

// 保存参数编辑
const saveParamEdit = async () => {
  try {
    await editParamFormRef.value.validate()
    // 更新设备信息
    deviceInfo.realTimeVoltage = editParamForm.realTimeVoltage
    deviceInfo.realTimeCurrent = editParamForm.realTimeCurrent
    deviceInfo.realTimeTemp = editParamForm.realTimeTemp
    deviceInfo.realTimeSpeed = editParamForm.realTimeSpeed
    deviceInfo.maintainCycle = editParamForm.maintainCycle
    
    // 重新初始化图表
    initTrendChart()
    initPowerChart()
    
    editParamDialogVisible.value = false
    ElMessage.success('参数编辑成功')
  } catch (error) {
    ElMessage.error('请填写必填项')
  }
}

// 打开更换值守人员弹窗
const openChangeGuardianDialog = () => {
  guardianForm.guardianId = deviceInfo.guardian.id.toString()
  guardianForm.remark = ''
  changeGuardianDialogVisible.value = true
}

// 保存值守人员更换（修复guardianMap链接错误）
const saveGuardianChange = async () => {
  try {
    await guardianFormRef.value.validate()
    // 更新值守人员信息
    const guardianMap = {
      '101': { id: 101, name: '李四', role: '操作员', avatar: 'https://cube.elemecdn.com/0/88/03b0d39583f48206768a7534e55bc.png', onDuty: true },
      '102': { id: 102, name: '王五', role: '操作员', avatar: 'https://cube.elemecdn.com/9/c2/f0ee8a3c7c9638a54940382568c9d.png', onDuty: true },
      '103': { id: 103, name: '赵六', role: '查看员', avatar: 'https://cube.elemecdn.com/6/94/4d3ea5c0c9446b28c.png', onDuty: true }
    }
    deviceInfo.guardian = guardianMap[guardianForm.guardianId]
    // 记录操作日志
    deviceInfo.operationLogs.unshift({
      operateTime: new Date().toLocaleString('zh-CN'),
      operator: currentUser.name,
      operation: `更换值守人员为${guardianMap[guardianForm.guardianId].name}（备注：${guardianForm.remark || '无'}）`,
      result: true
    })
    changeGuardianDialogVisible.value = false
    ElMessage.success('值守人员更换成功')
  } catch (error) {
    ElMessage.error('请选择值守人员')
  }
}

// 打开新增异常记录弹窗
const openAddExceptionDialog = () => {
  exceptionForm.exceptionType = ''
  exceptionForm.exceptionTime = ''
  exceptionForm.exceptionDesc = ''
  addExceptionDialogVisible.value = true
}

// 保存新增异常记录
const saveExceptionRecord = async () => {
  try {
    await exceptionFormRef.value.validate()
    const newException = {
      exceptionTime: exceptionForm.exceptionTime,
      exceptionType: exceptionForm.exceptionType,
      exceptionDesc: exceptionForm.exceptionDesc,
      handler: '',
      handleStatus: '未处理'
    }
    deviceInfo.exceptionRecords.unshift(newException)
    addExceptionDialogVisible.value = false
    ElMessage.success('异常记录新增成功')
  } catch (error) {
    ElMessage.error('请填写完整异常信息')
  }
}

// 10. 生命周期（修复图表销毁逻辑）
onMounted(() => {
  setTimeout(() => getDeviceDetail(), 500) // 模拟接口延迟
})

onUnmounted(() => {
  // 销毁所有图表实例
  const destroyChart = (chart) => {
    if (chart) {
      chart.dispose()
    }
  }
  destroyChart(trendChart)
  destroyChart(powerChart)
  destroyChart(statusPieChart)
  destroyChart(exceptionChart)
  destroyChart(chartDetailInstance)
  
  // 正确移除所有resize监听（使用保存的函数引用）
  Object.values(resizeHandlers).forEach(handler => {
    if (handler) {
      window.removeEventListener('resize', handler)
    }
  })
})
</script>

<style scoped>
.device-detail-container {
  padding: 20px;
  background: linear-gradient(180deg, #f5f7fa 0%, #eef2f7 100%);
  min-height: 100vh;
}

.header-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  flex-wrap: wrap;
  gap: 10px;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.content-wrapper {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

/* 维保提醒样式（补充缺失样式） */
.maintain-alert {
  padding: 12px 16px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
  color: #fff;
}
.maintain-alert-danger {
  background-color: #f56c6c;
}
.maintain-alert-warning {
  background-color: #e6a23c;
}
.maintain-alert-info {
  background-color: #409eff;
}

/* 信息卡片 */
.info-card {
  border-radius: 16px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.08);
  transition: all 0.3s ease;
}
.info-card:hover {
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.12);
}

.info-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
  padding-bottom: 16px;
  border-bottom: 1px solid #e8eaec;
}

.info-title {
  font-size: 18px;
  font-weight: 600;
  color: #1f2937;
  margin-left: 10px;
}

.status-badge {
  animation: flash 1.5s infinite;
}
@keyframes flash {
  0% { opacity: 1; }
  50% { opacity: 0.6; }
  100% { opacity: 1; }
}

.info-descriptions {
  --el-descriptions-item-label-color: #475569;
  --el-descriptions-item-content-color: #1f2937;
}

/* 人员卡片 */
.person-card {
  border-radius: 16px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.08);
  transition: all 0.3s ease;
}
.person-card:hover {
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.12);
}

.guardian-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px;
  background: #f8fafc;
  border-radius: 12px;
  height: 100%;
}

.guardian-avatar {
  margin-right: 16px;
}

.guardian-info {
  flex: 1;
}
.guardian-info h4 {
  margin: 0 0 4px 0;
  color: #1f2937;
}
.guardian-info .role {
  margin: 0 0 8px 0;
  color: #64748b;
  font-size: 14px;
}

/* 图表区域 */
.chart-row {
  margin-bottom: 20px;
}

.chart-card {
  border-radius: 16px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.08);
  transition: all 0.3s ease;
  height: 100%;
}
.chart-card:hover {
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.12);
}

.chart-title {
  font-size: 16px;
  font-weight: 600;
  color: #333;
  margin-bottom: 16px;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 0 4px;
}

.chart-container {
  width: 100%;
  height: 350px;
}

/* 图表详情弹窗样式（补充缺失样式） */
.chart-detail-container {
  width: 100%;
  height: 500px;
}

/* 异常追查模块 */
.exception-card {
  border-radius: 16px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.08);
  transition: all 0.3s ease;
}
.exception-card:hover {
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.12);
}

.exception-filter {
  margin-bottom: 16px;
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

/* 响应式适配 */
@media (max-width: 1200px) {
  .chart-container {
    height: 300px;
  }
  .chart-detail-container {
    height: 400px;
  }
}
@media (max-width: 768px) {
  .info-descriptions {
    --el-descriptions-column: 1 !important;
  }
  .chart-container {
    height: 250px;
  }
  .chart-detail-container {
    height: 300px;
  }
  .guardian-card {
    flex-direction: column;
    text-align: center;
  }
  .guardian-avatar {
    margin-right: 0;
    margin-bottom: 8px;
  }
}
</style>
