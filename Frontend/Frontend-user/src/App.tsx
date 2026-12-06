import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { CgvPage } from "./pages/CgvPage";
import { DownloadPage } from "./pages/DownloadPage";
import { EbookPage } from "./pages/EbookPage";
import { HomePage } from "./pages/HomePage";
import { MentionsLegalesPage } from "./pages/MentionsLegalesPage";
import { OrderStatusPage } from "./pages/OrderStatusPage";
import { ResendDownloadPage } from "./pages/ResendDownloadPage";

export function App() {
  return (
    <BrowserRouter>
      <Layout>
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/ebooks/:slug" element={<EbookPage />} />
          <Route path="/orders/:publicId" element={<OrderStatusPage />} />
          <Route path="/downloads/resend" element={<ResendDownloadPage />} />
          <Route path="/downloads/:token" element={<DownloadPage />} />
          <Route path="/mentions-legales" element={<MentionsLegalesPage />} />
          <Route path="/cgv" element={<CgvPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Layout>
    </BrowserRouter>
  );
}
