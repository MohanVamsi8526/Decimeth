import { useEffect } from "react";

import {
  BrowserRouter,
  Routes,
  Route,
  Navigate,
  useLocation
} from "react-router-dom";

import LandingPage from "./pages/LandingPage";
import AuthPage from "./pages/AuthPage";
import Dashboard from "./pages/Dashboard";

import "./index.css";


function ScrollToTop() {
  const { pathname } = useLocation();

  useEffect(() => {
    window.scrollTo({
      top: 0,
      behavior: "instant"
    });
  }, [pathname]);

  return null;
}


export default function App() {
  return (
    <BrowserRouter>

      <ScrollToTop />

      <Routes>

        {/* Landing page */}
        <Route
          path="/"
          element={<LandingPage />}
        />

        {/* Login page */}
        <Route
          path="/login"
          element={<AuthPage key="login" mode="login" />}
        />

        {/* Registration page */}
        <Route
          path="/register"
          element={<AuthPage key="register" mode="register" />}
        />

        {/* Signup alias */}
        <Route
          path="/signup"
          element={<Navigate to="/register" replace />}
        />

        {/* Dashboard and all nested workspace pages */}
        <Route
          path="/dashboard/*"
          element={<Dashboard />}
        />

        {/* Invalid routes */}
        <Route
          path="*"
          element={<Navigate to="/" replace />}
        />

      </Routes>

    </BrowserRouter>
  );
}