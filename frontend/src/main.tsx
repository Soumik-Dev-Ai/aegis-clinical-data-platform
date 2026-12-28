import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "./index.css";
import App from "./App";
import { fontsReady } from "./fonts";

const root = createRoot(document.getElementById("root")!);

void fontsReady().then(() =>
  root.render(
    <StrictMode>
      <App />
    </StrictMode>,
  ),
);
