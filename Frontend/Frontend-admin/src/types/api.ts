export interface ApiErrorBody {
  code: string;
  message: string;
  details: unknown;
  request_id: string;
}

export interface ApiErrorEnvelope {
  error: ApiErrorBody;
}

export type UserRole = "customer" | "admin" | "super_admin";

export interface LoginRequest {
  email: string;
  password: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

export interface AdminRead {
  id: string;
  email: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
}

export interface AdminListResponse {
  items: AdminRead[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface AdminCreate {
  email: string;
  password: string;
  role: "admin" | "super_admin";
}

export interface AdminUpdate {
  is_active?: boolean;
  password?: string;
}

export interface SiteSettings {
  maintenance_mode: boolean;
  maintenance_message: string;
  show_reviews_count: boolean;
  show_purchases_count: boolean;
  payments_enabled: boolean;
}

export type SiteSettingsUpdate = Partial<SiteSettings>;

export interface AdminEbookRead {
  id: string;
  title: string;
  slug: string;
  description: string;
  summary: string;
  price: number;
  cover_url: string;
  has_pdf: boolean;
  preview_video_id: string | null;
  is_published: boolean;
  deleted_at: string | null;
  created_at: string;
}

export interface AdminEbookListResponse {
  items: AdminEbookRead[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface EbookCreate {
  title: string;
  description: string;
  summary?: string | null;
  price: number;
}

export interface EbookUpdate {
  title?: string;
  description?: string;
  summary?: string;
  price?: number;
  is_published?: boolean;
}

export type VideoProviderType = "cloudflare_stream" | "external_url";
export type VideoStatus = "uploading" | "processing" | "ready" | "failed";

export interface VideoUploadTicket {
  video_id: string;
  provider_video_id: string;
  upload_url: string;
}

export interface ExternalVideoCreate {
  url: string;
}

export interface VideoRead {
  id: string;
  ebook_id: string;
  provider: VideoProviderType;
  provider_video_id: string | null;
  external_url: string | null;
  status: VideoStatus;
  duration_seconds: number | null;
  thumbnail_url: string | null;
  hls_url: string | null;
  embed_url: string | null;
  created_at: string;
}

export interface ReviewRead {
  id: string;
  author_name: string;
  rating: number;
  comment: string | null;
  created_at: string;
}

export interface AdminReviewRead extends ReviewRead {
  ebook_id: string;
  ebook_title: string;
  is_approved: boolean;
}

export interface AdminReviewListResponse {
  items: AdminReviewRead[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export type ReviewStatusFilter = "pending" | "approved" | "all";

export type OrderStatus =
  | "pending"
  | "paid"
  | "failed"
  | "refunded"
  | "expired"
  | "manual_review";

export type FulfillmentStatus = "pending" | "done" | "failed";

export interface AdminOrderRead {
  id: string;
  buyer_name: string;
  buyer_email: string;
  ebook_id: string;
  ebook_title: string;
  ebook_slug: string;
  amount: number;
  original_amount: number;
  discount_amount: number;
  coupon_code: string | null;
  currency: string;
  status: OrderStatus;
  provider: string;
  provider_reference: string | null;
  payment_url: string | null;
  payment_expires_at: string | null;
  payment_failure_reason: string | null;
  payment_method_used: string | null;
  net_amount: number | null;
  paid_at: string | null;
  created_at: string;
  fulfillment_status: FulfillmentStatus;
}

export interface AdminOrderListResponse {
  items: AdminOrderRead[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export type CouponType = "percent" | "fixed";

export interface AdminCouponRead {
  id: string;
  code: string;
  type: CouponType;
  value: number;
  ebook_id: string | null;
  ebook_title: string | null;
  max_uses: number | null;
  uses_count: number;
  starts_at: string | null;
  expires_at: string | null;
  is_active: boolean;
  created_at: string;
}

export interface CouponListResponse {
  items: AdminCouponRead[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface CouponCreate {
  code: string;
  type: CouponType;
  value: number;
  ebook_id?: string | null;
  max_uses?: number | null;
  starts_at?: string | null;
  expires_at?: string | null;
  is_active?: boolean;
}

export interface CouponUpdate {
  code?: string;
  type?: CouponType;
  value?: number;
  ebook_id?: string | null;
  max_uses?: number | null;
  starts_at?: string | null;
  expires_at?: string | null;
  is_active?: boolean;
}

export interface AdminOrderFilters {
  status?: OrderStatus | "";
  ebook_slug?: string;
  email?: string;
  date_from?: string;
  date_to?: string;
  page?: number;
  page_size?: number;
}

export interface AdminDownloadTokenRead {
  id: string;
  expires_at: string;
  max_downloads: number;
  download_count: number;
  revoked_at: string | null;
  created_at: string;
}

export interface AdminDownloadEventRead {
  id: string;
  token_id: string;
  order_id: string;
  ip_hash: string | null;
  user_agent: string | null;
  created_at: string;
}

export interface AdminOrderDownloadsResponse {
  tokens: AdminDownloadTokenRead[];
  events: AdminDownloadEventRead[];
}

export interface WatermarkTraceResponse {
  found: boolean;
  watermark_id: string | null;
  order_id: string | null;
  buyer_name: string | null;
  buyer_email: string | null;
  ebook_title: string | null;
  ordered_at: string | null;
}

export interface OverviewMetrics {
  revenue: number;
  orders_paid: number;
  average_order_value: number;
  page_views: number;
  unique_visitors: number;
  conversion_rate: number;
}

export interface StatsOverview extends OverviewMetrics {
  from: string;
  to: string;
  previous_from: string;
  previous_to: string;
  previous: OverviewMetrics;
  comparison: Record<string, number | null>;
}

export interface TimeseriesPoint {
  period: string;
  value: number;
}

export type StatsMetric = "revenue" | "orders" | "visits" | "visitors";
export type StatsGranularity = "day" | "week" | "month";

export interface StatsTimeseries {
  from: string;
  to: string;
  metric: StatsMetric;
  granularity: StatsGranularity;
  points: TimeseriesPoint[];
}

export interface EbookStatItem {
  ebook_id: string;
  title: string;
  slug: string;
  orders_paid: number;
  revenue: number;
  refunded_amount: number;
  net_revenue: number;
}

export interface StatsEbooks {
  from: string;
  to: string;
  items: EbookStatItem[];
}

export interface PageStatItem {
  path: string;
  page_views: number;
}

export interface StatsPages {
  from: string;
  to: string;
  items: PageStatItem[];
}

export interface ReferrerStatItem {
  referrer: string;
  page_views: number;
}

export interface StatsReferrers {
  from: string;
  to: string;
  items: ReferrerStatItem[];
}

export interface PaymentMethodStatItem {
  payment_method: string;
  total_orders: number;
  successful_orders: number;
  failed_orders: number;
  success_rate: number;
  failure_rate: number;
  fees: number;
}

export interface StatsPayments {
  from: string;
  to: string;
  items: PaymentMethodStatItem[];
  total_fees: number;
}

export interface StatsFunnel {
  from: string;
  to: string;
  page_views: number;
  ebook_page_views: number;
  orders_created: number;
  orders_paid: number;
}
