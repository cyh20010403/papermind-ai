/**
 * Axios HTTP 客户端
 *
 * 统一配置:
 *   - baseURL: 通过 Vite proxy 转发到后端
 *   - 超时: 30s (流式请求单独控制)
 *   - 响应拦截器: 统一错误处理
 */

import axios, { AxiosError, type AxiosInstance, type AxiosResponse } from 'axios'
import { ElMessage } from 'element-plus'
import type { ApiError } from '@/types/api'

/** 创建 Axios 实例 */
const client: AxiosInstance = axios.create({
  baseURL: '/api/v1',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
})

/** 响应拦截器 — 统一错误处理 */
client.interceptors.response.use(
  (response: AxiosResponse) => response,
  (error: AxiosError<ApiError>) => {
    const status = error.response?.status
    const data = error.response?.data

    let message = '请求失败，请稍后重试'

    if (data?.error?.message) {
      message = data.error.message
    } else if (status === 404) {
      message = '请求的资源不存在'
    } else if (status === 502) {
      message = '服务暂时不可用，请检查后端服务'
    } else if (status === 413) {
      message = '文件大小超限'
    } else if (error.code === 'ECONNABORTED') {
      // 检测是否为文件上传请求
      const isUpload = error.config?.url?.includes('upload')
      message = isUpload
        ? '上传超时，请确认文件大小不超过 50MB，或检查后端服务是否运行'
        : '请求超时，请检查网络连接'
    }

    ElMessage.error(message)
    return Promise.reject(error)
  }
)

export default client
