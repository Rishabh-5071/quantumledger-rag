import { createRoot } from "react-dom/client";
import App from "./App.tsx";
import "./index.css";
import { AuthProvider } from "./context/AuthContext.tsx"; // ← ADD THIS

createRoot(document.getElementById("root")!).render(
  <AuthProvider> {/* ← WRAP APP WITH AuthProvider */}
    <App />
  </AuthProvider>
);
