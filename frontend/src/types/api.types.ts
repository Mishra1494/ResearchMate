export interface ApiErrorDetail {
  code: string;
  message: string;
  details?: Record<string, unknown>;
  retryable?: boolean;
}

export interface ApiResponse<T> {
  success: true;
  data: T;
  error: null;
  request_id: string;
}

export interface ApiErrorResponse {
  success: false;
  data: null;
  error: ApiErrorDetail;
  request_id: string;
  timestamp: string;
}

export interface PaginationMeta {
  next_cursor: string | null;
  has_more: boolean;
}

export interface PaginatedData<T> {
  items: T[];
  pagination: PaginationMeta;
}

export class ApiException extends Error {
  public readonly status: number;
  public readonly code: string;
  public readonly details?: Record<string, unknown>;
  public readonly requestId?: string;
  public readonly retryable: boolean;
  public readonly timestamp?: string;

  constructor(params: {
    status: number;
    code: string;
    message: string;
    details?: Record<string, unknown>;
    requestId?: string;
    retryable?: boolean;
    timestamp?: string;
  }) {
    super(params.message);
    this.name = "ApiException";
    this.status = params.status;
    this.code = params.code;
    this.details = params.details;
    this.requestId = params.requestId;
    this.retryable = params.retryable ?? false;
    this.timestamp = params.timestamp;
  }
}
