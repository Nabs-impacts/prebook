import { apiRequest, apiUrl } from "./client";
import type {
  CouponValidationRequest,
  CouponValidationResponse,
  DownloadResendRequest,
  EbookDetail,
  EbookListResponse,
  GenericMessageResponse,
  OrderClaimResponse,
  OrderCreate,
  OrderCreateResponse,
  OrderStatusResponse,
  PageViewCreate,
  ReviewCreate,
  ReviewListResponse,
  ReviewRead,
  SiteSettings,
} from "../types/api";

export function fetchPublicSettings(signal?: AbortSignal): Promise<SiteSettings> {
  return apiRequest<SiteSettings>("/api/v1/public/settings", { signal });
}

export function fetchEbooks(
  page = 1,
  pageSize = 20,
  signal?: AbortSignal,
): Promise<EbookListResponse> {
  const params = new URLSearchParams({
    page: String(page),
    page_size: String(pageSize),
  });
  return apiRequest<EbookListResponse>(`/api/v1/ebooks?${params.toString()}`, {
    signal,
  });
}

export function fetchEbookDetail(
  slug: string,
  signal?: AbortSignal,
): Promise<EbookDetail> {
  return apiRequest<EbookDetail>(
    `/api/v1/ebooks/${encodeURIComponent(slug)}`,
    { signal },
  );
}

export function fetchEbookReviews(
  slug: string,
  page = 1,
  pageSize = 10,
  signal?: AbortSignal,
): Promise<ReviewListResponse> {
  const params = new URLSearchParams({
    page: String(page),
    page_size: String(pageSize),
  });
  return apiRequest<ReviewListResponse>(
    `/api/v1/ebooks/${encodeURIComponent(slug)}/reviews?${params.toString()}`,
    { signal },
  );
}

export function createEbookReview(
  slug: string,
  payload: ReviewCreate,
): Promise<ReviewRead> {
  return apiRequest<ReviewRead>(
    `/api/v1/ebooks/${encodeURIComponent(slug)}/reviews`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
  );
}

export function createOrder(
  payload: OrderCreate,
  idempotencyKey: string,
): Promise<OrderCreateResponse> {
  return apiRequest<OrderCreateResponse>("/api/v1/orders", {
    method: "POST",
    headers: {
      "Idempotency-Key": idempotencyKey,
    },
    body: JSON.stringify(payload),
  });
}

export function validateCoupon(
  payload: CouponValidationRequest,
  signal?: AbortSignal,
): Promise<CouponValidationResponse> {
  return apiRequest<CouponValidationResponse>("/api/v1/coupons/validate", {
    method: "POST",
    body: JSON.stringify(payload),
    signal,
  });
}

export function fetchOrderStatus(
  publicId: string,
  signal?: AbortSignal,
): Promise<OrderStatusResponse> {
  return apiRequest<OrderStatusResponse>(
    `/api/v1/orders/${encodeURIComponent(publicId)}/status`,
    { signal },
  );
}

export function claimOrderDownload(
  publicId: string,
  token: string,
): Promise<OrderClaimResponse> {
  return apiRequest<OrderClaimResponse>(
    `/api/v1/orders/${encodeURIComponent(publicId)}/claim-download`,
    {
      method: "POST",
      body: JSON.stringify({ token }),
    },
  );
}

export function resendDownloadLink(
  payload: DownloadResendRequest,
): Promise<GenericMessageResponse> {
  return apiRequest<GenericMessageResponse>("/api/v1/downloads/resend", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function downloadEndpointUrl(token: string): string {
  return apiUrl(`/api/v1/downloads/${encodeURIComponent(token)}`);
}

export async function trackPageView(payload: PageViewCreate): Promise<void> {
  try {
    await fetch(apiUrl("/api/v1/track/pageview"), {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
      keepalive: true,
    });
  } catch {
    return;
  }
}
