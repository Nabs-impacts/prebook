import http from "k6/http";
import { check, sleep } from "k6";
import { uuidv4 } from "https://jslib.k6.io/k6-utils/1.4.0/index.js";

const BASE_URL = __ENV.BASE_URL || "https://prebook.example";
const EBOOK_SLUG = __ENV.EBOOK_SLUG || "ebook-test";
const ORDER_EMAIL = __ENV.ORDER_EMAIL || "loadtest@example.com";

const scenarios = {
  catalogue: {
    executor: "constant-vus",
    vus: Number(__ENV.CATALOGUE_VUS || 30),
    duration: __ENV.DURATION || "2m",
    exec: "catalogue",
  },
  tracking: {
    executor: "constant-vus",
    vus: Number(__ENV.TRACKING_VUS || 20),
    duration: __ENV.DURATION || "2m",
    exec: "tracking",
  },
};

const thresholds = {
  http_req_failed: ["rate<0.01"],
  "http_req_duration{scenario:catalogue}": ["p(95)<300"],
  "http_req_duration{scenario:tracking}": ["p(95)<150"],
};

if (__ENV.ORDERS_ENABLED !== "0") {
  scenarios.orders = {
    executor: "constant-arrival-rate",
    rate: Number(__ENV.ORDER_RATE || 5),
    timeUnit: "1s",
    duration: __ENV.ORDER_DURATION || "1m",
    preAllocatedVUs: 10,
    maxVUs: 50,
    exec: "orders",
  };
  thresholds["http_req_duration{scenario:orders}"] = ["p(95)<800"];
}

export const options = { scenarios, thresholds };

export function catalogue() {
  const list = http.get(`${BASE_URL}/api/v1/ebooks?page=1&page_size=20`, {
    tags: { name: "ebooks_list" },
  });
  check(list, { "list 200": (response) => response.status === 200 });

  const detail = http.get(`${BASE_URL}/api/v1/ebooks/${EBOOK_SLUG}`, {
    tags: { name: "ebook_detail" },
  });
  check(detail, { "detail 200": (response) => response.status === 200 });

  const reviews = http.get(
    `${BASE_URL}/api/v1/ebooks/${EBOOK_SLUG}/reviews?page=1&page_size=10`,
    { tags: { name: "ebook_reviews" } },
  );
  check(reviews, { "reviews 200": (response) => response.status === 200 });
  sleep(0.2);
}

export function tracking() {
  const response = http.post(
    `${BASE_URL}/api/v1/track/pageview`,
    JSON.stringify({
      path: "/ebooks/ebook-test",
      referrer: "https://www.google.com/search",
    }),
    {
      headers: { "Content-Type": "application/json" },
      tags: { name: "track_pageview" },
    },
  );
  check(response, { "tracking 204": (result) => result.status === 204 });
  sleep(0.1);
}

export function orders() {
  const response = http.post(
    `${BASE_URL}/api/v1/orders`,
    JSON.stringify({
      ebook_slug: EBOOK_SLUG,
      buyer_name: "Load Test",
      buyer_email: ORDER_EMAIL,
    }),
    {
      headers: {
        "Content-Type": "application/json",
        "Idempotency-Key": uuidv4(),
      },
      tags: { name: "create_order" },
    },
  );
  check(response, {
    "order 201 ou 429": (result) => result.status === 201 || result.status === 429,
  });
  sleep(0.5);
}
