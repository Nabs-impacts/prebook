export interface ApiErrorBody {
  code: string;
  message: string;
  details: unknown;
  request_id: string;
}

export interface ApiErrorEnvelope {
  error: ApiErrorBody;
}

export interface SiteSettings {
  maintenance_mode: boolean;
  maintenance_message: string;
  show_reviews_count: boolean;
  show_purchases_count: boolean;
  payments_enabled: boolean;
}

export type VideoProviderType = "cloudflare_stream" | "external_url";

export interface EbookVideo {
  provider: VideoProviderType;
  hls_url: string | null;
  thumbnail_url: string | null;
  duration_seconds: number | null;
  embed_url: string | null;
}

export interface EbookListItem {
  id: string;
  title: string;
  slug: string;
  price: number;
  cover_url: string;
  summary: string;
  reviews_count: number | null;
  purchases_count: number | null;
}

export interface EbookListResponse {
  items: EbookListItem[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface EbookDetail {
  id: string;
  title: string;
  slug: string;
  description: string;
  summary: string;
  price: number;
  cover_url: string;
  preview_video_id: string | null;
  video: EbookVideo | null;
  average_rating: number | null;
  reviews_count: number | null;
  purchases_count: number | null;
}

export interface ReviewCreate {
  author_name: string;
  rating: number;
  comment?: string | null;
}

export interface ReviewRead {
  id: string;
  author_name: string;
  rating: number;
  comment: string | null;
  created_at: string;
}

export interface ReviewListResponse {
  items: ReviewRead[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export type OrderStatus =
  | "pending"
  | "paid"
  | "failed"
  | "refunded"
  | "expired"
  | "manual_review";

export interface OrderCreate {
  ebook_slug: string;
  buyer_name: string;
  buyer_email: string;
  buyer_phone?: string | null;
  coupon_code?: string | null;
  payment_method?: string | null;
}

export interface OrderCreateResponse {
  public_id: string | null;
  status: OrderStatus;
  amount: number;
  original_amount: number;
  discount_amount: number;
  coupon_code: string | null;
  currency: string;
  provider: string;
  payment_url: string | null;
  payment_expires_at: string | null;
  created_at: string;
  delivery_email: string | null;
  claim_token: string | null;
}

export type FulfillmentStatus = "pending" | "done" | "failed";

export interface OrderStatusResponse {
  public_id: string;
  status: OrderStatus;
  amount: number;
  original_amount: number;
  discount_amount: number;
  currency: string;
  provider: string;
  payment_url: string | null;
  payment_expires_at: string | null;
  created_at: string;
  paid_at: string | null;
  fulfillment_status: FulfillmentStatus;
}

export interface OrderClaimResponse {
  download_url: string;
}

export interface CouponValidationRequest {
  ebook_slug: string;
  code: string;
}

export interface CouponValidationResponse {
  code: string;
  original: number;
  discount: number;
  total: number;
  original_amount: number;
  discount_amount: number;
  currency: string;
}

export interface DownloadResendRequest {
  order_public_id: string;
  email: string;
}

export interface GenericMessageResponse {
  message: string;
}

export interface PageViewCreate {
  path: string;
  referrer?: string | null;
}
