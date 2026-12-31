import { apiDownloadBlob, apiRequest } from "./client";
import type {
  AdminCreate,
  AdminEbookListResponse,
  AdminEbookRead,
  AdminListResponse,
  AdminOrderDownloadsResponse,
  AdminOrderFilters,
  AdminOrderListResponse,
  AdminOrderRead,
  AdminRead,
  AdminCouponRead,
  CouponCreate,
  CouponListResponse,
  CouponUpdate,
  AdminReviewListResponse,
  AdminUpdate,
  EbookCreate,
  EbookUpdate,
  ExternalVideoCreate,
  LoginRequest,
  ReviewRead,
  ReviewStatusFilter,
  SiteSettings,
  SiteSettingsUpdate,
  StatsEbooks,
  StatsFunnel,
  StatsGranularity,
  StatsMetric,
  StatsOverview,
  StatsPages,
  StatsPayments,
  StatsReferrers,
  StatsTimeseries,
  TokenResponse,
  VideoRead,
  VideoUploadTicket,
  WatermarkTraceResponse,
} from "../types/api";

export function login(payload: LoginRequest): Promise<TokenResponse> {
  return apiRequest<TokenResponse>("/api/v1/auth/login", {
    method: "POST",
    auth: false,
    body: JSON.stringify(payload),
  });
}

export function logout(refreshToken: string | null): Promise<void> {
  return apiRequest<void>("/api/v1/auth/logout", {
    method: "POST",
    body: JSON.stringify({ refresh_token: refreshToken }),
  });
}

export function fetchMe(signal?: AbortSignal): Promise<AdminRead> {
  return apiRequest<AdminRead>("/api/v1/auth/me", { signal });
}

function buildDateParams(
  from?: string,
  to?: string,
  extra: Record<string, string> = {},
): string {
  const params = new URLSearchParams(extra);
  if (from) {
    params.set("from", from);
  }
  if (to) {
    params.set("to", to);
  }
  const qs = params.toString();
  return qs ? `?${qs}` : "";
}

export function fetchStatsOverview(
  from?: string,
  to?: string,
  signal?: AbortSignal,
): Promise<StatsOverview> {
  return apiRequest<StatsOverview>(
    `/api/v1/admin/stats/overview${buildDateParams(from, to)}`,
    { signal },
  );
}

export function fetchStatsTimeseries(
  metric: StatsMetric,
  granularity: StatsGranularity,
  from?: string,
  to?: string,
  signal?: AbortSignal,
): Promise<StatsTimeseries> {
  return apiRequest<StatsTimeseries>(
    `/api/v1/admin/stats/timeseries${buildDateParams(from, to, { metric, granularity })}`,
    { signal },
  );
}

export function fetchStatsEbooks(
  from?: string,
  to?: string,
  signal?: AbortSignal,
): Promise<StatsEbooks> {
  return apiRequest<StatsEbooks>(
    `/api/v1/admin/stats/ebooks${buildDateParams(from, to)}`,
    { signal },
  );
}

export function fetchStatsPages(
  from?: string,
  to?: string,
  limit = 10,
  signal?: AbortSignal,
): Promise<StatsPages> {
  return apiRequest<StatsPages>(
    `/api/v1/admin/stats/pages${buildDateParams(from, to, { limit: String(limit) })}`,
    { signal },
  );
}

export function fetchStatsReferrers(
  from?: string,
  to?: string,
  limit = 10,
  signal?: AbortSignal,
): Promise<StatsReferrers> {
  return apiRequest<StatsReferrers>(
    `/api/v1/admin/stats/referrers${buildDateParams(from, to, { limit: String(limit) })}`,
    { signal },
  );
}

export function fetchStatsPayments(
  from?: string,
  to?: string,
  signal?: AbortSignal,
): Promise<StatsPayments> {
  return apiRequest<StatsPayments>(
    `/api/v1/admin/stats/payments${buildDateParams(from, to)}`,
    { signal },
  );
}

export function fetchStatsFunnel(
  from?: string,
  to?: string,
  signal?: AbortSignal,
): Promise<StatsFunnel> {
  return apiRequest<StatsFunnel>(
    `/api/v1/admin/stats/funnel${buildDateParams(from, to)}`,
    { signal },
  );
}

export function exportStatsCsv(
  from?: string,
  to?: string,
): Promise<{ blob: Blob; filename: string }> {
  return apiDownloadBlob(
    `/api/v1/admin/stats/export.csv${buildDateParams(from, to)}`,
    "orders.csv",
  );
}

export function fetchAdminEbooks(
  page = 1,
  pageSize = 20,
  signal?: AbortSignal,
): Promise<AdminEbookListResponse> {
  const params = new URLSearchParams({
    page: String(page),
    page_size: String(pageSize),
  });
  return apiRequest<AdminEbookListResponse>(
    `/api/v1/admin/ebooks?${params.toString()}`,
    { signal },
  );
}

export function createAdminEbook(
  payload: EbookCreate,
): Promise<AdminEbookRead> {
  return apiRequest<AdminEbookRead>("/api/v1/admin/ebooks", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateAdminEbook(
  ebookId: string,
  payload: EbookUpdate,
): Promise<AdminEbookRead> {
  return apiRequest<AdminEbookRead>(`/api/v1/admin/ebooks/${ebookId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function publishAdminEbook(ebookId: string): Promise<AdminEbookRead> {
  return apiRequest<AdminEbookRead>(`/api/v1/admin/ebooks/${ebookId}/publish`, {
    method: "POST",
  });
}

export function unpublishAdminEbook(ebookId: string): Promise<AdminEbookRead> {
  return apiRequest<AdminEbookRead>(
    `/api/v1/admin/ebooks/${ebookId}/unpublish`,
    { method: "POST" },
  );
}

export function deleteAdminEbook(ebookId: string): Promise<void> {
  return apiRequest<void>(`/api/v1/admin/ebooks/${ebookId}`, {
    method: "DELETE",
  });
}

export function uploadAdminEbookPdf(
  ebookId: string,
  file: File,
): Promise<AdminEbookRead> {
  const form = new FormData();
  form.append("file", file);
  return apiRequest<AdminEbookRead>(`/api/v1/admin/ebooks/${ebookId}/pdf`, {
    method: "POST",
    body: form,
  });
}

export function uploadAdminEbookCover(
  ebookId: string,
  file: File,
): Promise<AdminEbookRead> {
  const form = new FormData();
  form.append("file", file);
  return apiRequest<AdminEbookRead>(`/api/v1/admin/ebooks/${ebookId}/cover`, {
    method: "POST",
    body: form,
  });
}

export function createVideoUploadUrl(
  ebookId: string,
): Promise<VideoUploadTicket> {
  return apiRequest<VideoUploadTicket>(
    `/api/v1/admin/ebooks/${ebookId}/video/upload-url`,
    { method: "POST" },
  );
}

export async function uploadVideoToDirectUrl(
  uploadUrl: string,
  file: File,
): Promise<void> {
  const form = new FormData();
  form.append("file", file);
  const response = await fetch(uploadUrl, {
    method: "POST",
    body: form,
  });
  if (!response.ok) {
    throw new Error(`Échec de l'envoi vidéo (${response.status}).`);
  }
}

export function attachExternalVideo(
  ebookId: string,
  payload: ExternalVideoCreate,
): Promise<VideoRead> {
  return apiRequest<VideoRead>(
    `/api/v1/admin/ebooks/${ebookId}/video/external`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
  );
}

export function detachVideo(ebookId: string): Promise<void> {
  return apiRequest<void>(`/api/v1/admin/ebooks/${ebookId}/video`, {
    method: "DELETE",
  });
}

export function refreshVideo(videoId: string): Promise<VideoRead> {
  return apiRequest<VideoRead>(`/api/v1/admin/videos/${videoId}/refresh`, {
    method: "POST",
  });
}

export function fetchAdminReviews(
  status: ReviewStatusFilter = "pending",
  page = 1,
  pageSize = 20,
  signal?: AbortSignal,
): Promise<AdminReviewListResponse> {
  const params = new URLSearchParams({
    status,
    page: String(page),
    page_size: String(pageSize),
  });
  return apiRequest<AdminReviewListResponse>(
    `/api/v1/admin/reviews?${params.toString()}`,
    { signal },
  );
}

export function approveAdminReview(reviewId: string): Promise<ReviewRead> {
  return apiRequest<ReviewRead>(`/api/v1/admin/reviews/${reviewId}/approve`, {
    method: "POST",
  });
}

export function deleteAdminReview(reviewId: string): Promise<void> {
  return apiRequest<void>(`/api/v1/admin/reviews/${reviewId}`, {
    method: "DELETE",
  });
}

export function fetchAdminOrders(
  filters: AdminOrderFilters = {},
  signal?: AbortSignal,
): Promise<AdminOrderListResponse> {
  const params = new URLSearchParams({
    page: String(filters.page ?? 1),
    page_size: String(filters.page_size ?? 20),
  });
  if (filters.status) {
    params.set("status", filters.status);
  }
  if (filters.ebook_slug) {
    params.set("ebook_slug", filters.ebook_slug);
  }
  if (filters.email) {
    params.set("email", filters.email);
  }
  if (filters.date_from) {
    params.set("date_from", filters.date_from);
  }
  if (filters.date_to) {
    params.set("date_to", filters.date_to);
  }
  return apiRequest<AdminOrderListResponse>(
    `/api/v1/admin/orders?${params.toString()}`,
    { signal },
  );
}

export function fetchAdminOrder(
  orderId: string,
  signal?: AbortSignal,
): Promise<AdminOrderRead> {
  return apiRequest<AdminOrderRead>(`/api/v1/admin/orders/${orderId}`, {
    signal,
  });
}

export function refundAdminOrder(orderId: string): Promise<AdminOrderRead> {
  return apiRequest<AdminOrderRead>(`/api/v1/admin/orders/${orderId}/refund`, {
    method: "POST",
  });
}

export function recheckAdminOrder(orderId: string): Promise<AdminOrderRead> {
  return apiRequest<AdminOrderRead>(
    `/api/v1/admin/orders/${orderId}/recheck`,
    { method: "POST" },
  );
}

export function fetchOrderDownloads(
  orderId: string,
  signal?: AbortSignal,
): Promise<AdminOrderDownloadsResponse> {
  return apiRequest<AdminOrderDownloadsResponse>(
    `/api/v1/admin/orders/${orderId}/downloads`,
    { signal },
  );
}

export function regenerateOrderDownload(
  orderId: string,
): Promise<AdminOrderDownloadsResponse> {
  return apiRequest<AdminOrderDownloadsResponse>(
    `/api/v1/admin/orders/${orderId}/regenerate`,
    { method: "POST" },
  );
}

export function resendAdminDelivery(orderId: string): Promise<void> {
  return apiRequest<void>(
    `/api/v1/admin/orders/${orderId}/resend-delivery`,
    { method: "POST" },
  );
}

export function revokeOrderDownloads(orderId: string): Promise<void> {
  return apiRequest<void>(`/api/v1/admin/orders/${orderId}/revoke`, {
    method: "POST",
  });
}

export function traceWatermark(file: File): Promise<WatermarkTraceResponse> {
  const form = new FormData();
  form.append("file", file);
  return apiRequest<WatermarkTraceResponse>("/api/v1/admin/watermarks/trace", {
    method: "POST",
    body: form,
  });
}

export function fetchAdminCoupons(
  page = 1,
  pageSize = 20,
  signal?: AbortSignal,
): Promise<CouponListResponse> {
  const params = new URLSearchParams({
    page: String(page),
    page_size: String(pageSize),
  });
  return apiRequest<CouponListResponse>(
    `/api/v1/admin/coupons?${params.toString()}`,
    { signal },
  );
}

export function createAdminCoupon(
  payload: CouponCreate,
): Promise<AdminCouponRead> {
  return apiRequest<AdminCouponRead>("/api/v1/admin/coupons", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateAdminCoupon(
  couponId: string,
  payload: CouponUpdate,
): Promise<AdminCouponRead> {
  return apiRequest<AdminCouponRead>(`/api/v1/admin/coupons/${couponId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function deleteAdminCoupon(couponId: string): Promise<void> {
  return apiRequest<void>(`/api/v1/admin/coupons/${couponId}`, {
    method: "DELETE",
  });
}

export function fetchAdminSettings(signal?: AbortSignal): Promise<SiteSettings> {
  return apiRequest<SiteSettings>("/api/v1/admin/settings", { signal });
}

export function updateAdminSettings(
  payload: SiteSettingsUpdate,
): Promise<SiteSettings> {
  return apiRequest<SiteSettings>("/api/v1/admin/settings", {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function fetchAdmins(
  page = 1,
  pageSize = 20,
  signal?: AbortSignal,
): Promise<AdminListResponse> {
  const params = new URLSearchParams({
    page: String(page),
    page_size: String(pageSize),
  });
  return apiRequest<AdminListResponse>(
    `/api/v1/admin/admins?${params.toString()}`,
    { signal },
  );
}

export function createAdmin(payload: AdminCreate): Promise<AdminRead> {
  return apiRequest<AdminRead>("/api/v1/admin/admins", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateAdmin(
  adminId: string,
  payload: AdminUpdate,
): Promise<AdminRead> {
  return apiRequest<AdminRead>(`/api/v1/admin/admins/${adminId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function deleteAdmin(adminId: string): Promise<void> {
  return apiRequest<void>(`/api/v1/admin/admins/${adminId}`, {
    method: "DELETE",
  });
}
