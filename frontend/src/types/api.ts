/** API 错误响应 */
export interface ApiError {
  error: {
    code: number
    message: string
    details?: Record<string, any>
  }
}

/** 分页参数 */
export interface PaginationParams {
  page?: number
  page_size?: number
}

/** 通用分页响应 */
export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  page_size: number
}
