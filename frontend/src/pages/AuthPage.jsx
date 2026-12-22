
import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';

import {
  ArrowRight,
  ArrowLeft,
  ArrowUpRight,
  Eye,
  EyeOff,
  ShieldCheck,
  Network,
  FileText,
  LoaderCircle,
} from 'lucide-react';

import { authAPI } from '../services/api';

import '../styles/auth.css';

/* DECIMETH BRAND */

function DecimethLogo() {
  return (
    <svg
      width="37"
      height="37"
      viewBox="0 0 48 48"
      fill="none"
      aria-hidden="true"
    >
      <path
        d="M9 5H23C35 5 43 13 43 24C43 28.7 41.4 32.4 38.5 35.5L7 9C5.5 7.5 6.5 5 9 5Z"
        fill="currentColor"
      />

      <path
        d="M7 15L34.5 39C31.2 41.6 27.1 43 22 43H11C8.8 43 7 41.2 7 39Z"
        fill="#A4AAB5"
      />
    </svg>
  );
}

/* GITHUB LOGO */

function GithubIcon() {
  return (
    <svg
      width="23"
      height="23"
      viewBox="0 0 24 24"
      fill="currentColor"
      aria-hidden="true"
    >
      <path d="M12 .75a11.25 11.25 0 0 0-3.56 21.92c.56.1.77-.24.77-.54v-2.1c-3.13.68-3.79-1.33-3.79-1.33-.51-1.3-1.25-1.64-1.25-1.64-1.03-.7.08-.69.08-.69 1.14.08 1.74 1.17 1.74 1.17 1.01 1.73 2.65 1.23 3.3.94.1-.73.39-1.23.71-1.51-2.5-.29-5.12-1.25-5.12-5.56 0-1.23.44-2.24 1.16-3.02-.12-.29-.5-1.43.11-2.98 0 0 .95-.3 3.1 1.15A10.8 10.8 0 0 1 12 6.19c.96 0 1.92.13 2.82.38 2.15-1.45 3.1-1.15 3.1-1.15.61 1.55.23 2.69.11 2.98.72.78 1.16 1.79 1.16 3.02 0 4.32-2.63 5.27-5.14 5.55.4.35.76 1.03.76 2.08v3.08c0 .3.2.65.78.54A11.25 11.25 0 0 0 12 .75Z" />
    </svg>
  );
}

/* AUTH PAGE */

export default function AuthPage({ mode }) {

  const navigate = useNavigate();

  const isRegister = mode === 'register';

  const [form, setForm] = useState({
    name: '',
    email: '',
    password: '',
  });

  const [showPassword, setShowPassword] = useState(false);

  const [loading, setLoading] = useState(false);

  const [error, setError] = useState('');

  function handleChange(event) {

    const { name, value } = event.target;

    setForm((previous) => ({
      ...previous,
      [name]: value,
    }));

    setError('');
  }

  async function handleSubmit(event) {

    event.preventDefault();

    setError('');

    if (isRegister && !form.name.trim()) {
      setError('Please enter your full name.');
      return;
    }

    if (!form.email.trim()) {
      setError('Please enter your email address.');
      return;
    }

    if (!form.password) {
      setError('Please enter your password.');
      return;
    }

    if (isRegister && form.password.length < 8) {
      setError('Password must contain at least 8 characters.');
      return;
    }

    setLoading(true);

    try {

      if (isRegister) {

        await authAPI.register({
          name: form.name.trim(),
          email: form.email.trim(),
          password: form.password,
        });

      } else {

        await authAPI.login({
          email: form.email.trim(),
          password: form.password,
        });

      }

      // Verify that the backend created a valid session.

      try {

        await authAPI.me();

        navigate('/dashboard', {
          replace: true,
        });

      } catch (sessionError) {

        // If registration did not automatically authenticate,
        // send the registered user to login.

        if (
          isRegister &&
          sessionError.status === 401
        ) {
          navigate('/login', {
            replace: true,
            state: {
              registered: true,
            },
          });

        } else {
          throw sessionError;
        }
      }

    } catch (error) {

      setError(
        error.message ||
        'Authentication failed. Please try again.'
      );

    } finally {

      setLoading(false);

    }
  }

  const intelligence = [
    {
      icon: Network,
      title: 'Understand the impact',
      description: 'Repository and dependency intelligence',
    },
    {
      icon: ShieldCheck,
      title: 'Verify the evidence',
      description: 'Traceable source-code references',
    },
    {
      icon: FileText,
      title: 'Plan with confidence',
      description: 'Actionable engineering reports',
    },
  ];

  return (

    <main className="auth-page">

      <header className="auth-header">

        <Link to="/" className="auth-brand">

          <DecimethLogo />

          <span>Decimeth</span>

        </Link>

        <Link to="/" className="auth-back-link">

          <ArrowLeft size={18} />

          Back to home

        </Link>

      </header>

      <div className="auth-layout">

        <section className="auth-form-section">

          <motion.div
            className="auth-form-container"
            initial={{ opacity: 0, y: 22 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{
              duration: 0.6,
              ease: 'easeOut',
            }}
          >

            <p className="auth-overline">
              YOUR ENGINEERING WORKSPACE
            </p>

            <h1>
              {isRegister
                ? 'Create your account.'
                : 'Welcome back.'}
            </h1>

            <p className="auth-description">

              {isRegister
                ? 'Start making better-informed engineering decisions with Decimeth.'
                : 'Sign in to your engineering intelligence workspace.'}

            </p>

            <a
              href="/api/auth/github/login"
              className="github-auth-button"
            >

              <GithubIcon />

              <span>Continue with GitHub</span>

              <ArrowUpRight size={19} />

            </a>

            <div className="auth-divider">

              <span />

              <p>or continue with email</p>

              <span />

            </div>

            <form onSubmit={handleSubmit}>

              {isRegister && (

                <div className="auth-field">

                  <label htmlFor="auth-name">
                    Full name
                  </label>

                  <input
                    id="auth-name"
                    type="text"
                    name="name"
                    placeholder="Enter your name"
                    autoComplete="name"
                    value={form.name}
                    onChange={handleChange}
                    required
                  />

                </div>

              )}

              <div className="auth-field">

                <label htmlFor="auth-email">
                  Email address
                </label>

                <input
                  id="auth-email"
                  type="email"
                  name="email"
                  placeholder="you@example.com"
                  autoComplete="email"
                  value={form.email}
                  onChange={handleChange}
                  required
                />

              </div>

              <div className="auth-field">

                <label htmlFor="auth-password">
                  Password
                </label>

                <div className="auth-password-field">

                  <input
                    id="auth-password"
                    type={showPassword ? 'text' : 'password'}
                    name="password"
                    placeholder={
                      isRegister
                        ? 'Create a password'
                        : 'Enter your password'
                    }
                    autoComplete={
                      isRegister
                        ? 'new-password'
                        : 'current-password'
                    }
                    value={form.password}
                    onChange={handleChange}
                    minLength={isRegister ? 8 : undefined}
                    required
                  />

                  <button
                    type="button"
                    className="password-toggle"
                    aria-label={
                      showPassword
                        ? 'Hide password'
                        : 'Show password'
                    }
                    onClick={() =>
                      setShowPassword(!showPassword)
                    }
                  >

                    {showPassword
                      ? <EyeOff size={20} />
                      : <Eye size={20} />}

                  </button>

                </div>

              </div>

              {isRegister && (

                <p className="auth-field-hint">
                  Use at least 8 characters.
                </p>

              )}

              {error && (

                <motion.div
                  initial={{ opacity: 0, y: -5 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="auth-error"
                  role="alert"
                >
                  {error}
                </motion.div>

              )}

              <button
                type="submit"
                className="auth-submit"
                disabled={loading}
              >

                {loading ? (

                  <>
                    <LoaderCircle
                      size={21}
                      className="auth-spinner"
                    />

                    Please wait...
                  </>

                ) : (

                  <>
                    {isRegister
                      ? 'Create account'
                      : 'Log in'}

                    <ArrowRight size={21} />
                  </>

                )}

              </button>

            </form>

            <p className="auth-switch">

              {isRegister
                ? 'Already have an account? '
                : 'New to Decimeth? '}

              <Link to={isRegister ? '/login' : '/register'}>

                {isRegister ? 'Log in' : 'Sign up'}

              </Link>

            </p>

          </motion.div>

        </section>

        <aside className="auth-visual-section">

          <div className="auth-grid-background" />

          <div className="auth-visual-glow" />

          <motion.div
            className="auth-visual-content"
            initial={{ opacity: 0, y: 25 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{
              duration: 0.8,
              delay: 0.15,
              ease: 'easeOut',
            }}
          >

            <div className="auth-visual-logo">
              <DecimethLogo />
            </div>

            <h2>
              Better decisions
              <br />
              <em>begin with context.</em>
            </h2>

            <p className="auth-visual-description">
              Understand your codebase before
              changing it.
            </p>

            <div className="auth-intelligence-list">

              {intelligence.map(
                ({ icon: Icon, title, description }, index) => (

                  <motion.div
                    key={title}
                    className="auth-intelligence-card"
                    initial={{
                      opacity: 0,
                      x: 20,
                    }}
                    animate={{
                      opacity: 1,
                      x: 0,
                    }}
                    transition={{
                      duration: 0.5,
                      delay: 0.25 + index * 0.12,
                    }}
                  >

                    <div className="auth-intelligence-icon">
                      <Icon size={25} strokeWidth={1.6} />
                    </div>

                    <div>

                      <h3>{title}</h3>

                      <p>{description}</p>

                    </div>

                  </motion.div>

                )
              )}

            </div>

          </motion.div>

          <div className="auth-visual-footer">
            Engineering decision intelligence.
          </div>

        </aside>

      </div>

    </main>
  );
}
