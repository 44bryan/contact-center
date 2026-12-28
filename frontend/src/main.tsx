import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import "@fontsource-variable/inter";
import "./index.css";
import "./styles/tokens.css";
import "./themes.css";
import "./styles/components.css";
import { ApiError } from "./lib/api";
import { AppProvider } from "./lib/app";
import { applyTheme, storedMode, storedTheme, systemDark } from "./theme";

// Before the first paint, so that the saved theme does not flash in late.
applyTheme(storedTheme(), storedMode() === "dark" || (storedMode() === "system" && systemDark()));

const queryClient = new QueryClient({ defaultOptions: {
  queries: { retry: (n, e) => n < 1 && !(e instanceof ApiError && e.status >= 400 && e.status < 500), staleTime: 5000, refetchOnWindowFocus: false },
  // Fail at once when offline. Never send a message later without the user knowing.
  mutations: { networkMode: "always" },
} });

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <QueryClientProvider client={queryClient}>
      <AppProvider>
        <App />
      </AppProvider>
    </QueryClientProvider>
  </React.StrictMode>,
);
