import "@fontsource-variable/atkinson-hyperlegible-next/wght.css";
import "@fontsource-variable/literata/wght.css";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "./App";
import "./styles/base.css";
import "./styles/ask.css";
import "./styles/answer.css";
import "./styles/document.css";
import "./styles/results.css";
import "./styles/summary.css";
import "./styles/health.css";
import "./styles/signin.css";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
