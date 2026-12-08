export function Brand({ auth = false }) {
  return (
    <a className={`brand${auth ? " auth-brand" : ""}`} href="./" aria-label={auth ? "Tamana" : "Tamana home"}>
      <span className="brand-mark" aria-hidden="true"><span></span><span></span><span></span><span></span></span>
      <span>tamana</span>
    </a>
  );
}

export default function AuthScreen({ visible, mode, onModeChange, onSubmit, error, busy }) {
  const registering = mode === "register";
  return (
    <section className="auth-screen" id="auth-screen" aria-labelledby="auth-title" hidden={!visible}>
      <div className="auth-card">
        <Brand auth />
        <p className="eyebrow"><span className="eyebrow-dot"></span> YOUR SPACE, YOUR PACE</p>
        <h1 id="auth-title">{registering ? "Create your account" : "Welcome back"}<span className="title-period">.</span></h1>
        <p className="auth-copy" id="auth-copy">{registering ? "A little space to organize what matters." : "Sign in to pick up where you left off."}</p>
        <div className="auth-mode-switch" role="group" aria-label="Choose sign in or register">
          <button className={!registering ? "is-active" : ""} type="button" aria-pressed={!registering} onClick={() => onModeChange("login")}>Sign in</button>
          <button className={registering ? "is-active" : ""} type="button" aria-pressed={registering} onClick={() => onModeChange("register")}>Create account</button>
        </div>
        <form id="auth-form" onSubmit={onSubmit}>
          <label className="field-label" htmlFor="auth-display-name" hidden={!registering}>Name</label>
          <input className="text-field" id="auth-display-name" name="display_name" autoComplete="name" maxLength="80" placeholder="Your name" hidden={!registering} required={registering} />
          <label className="field-label" htmlFor="auth-username">Username</label>
          <input className="text-field" id="auth-username" name="username" autoComplete="username" minLength="3" maxLength="30" pattern="[A-Za-z0-9_]{3,30}" autoCapitalize="none" spellCheck="false" required />
          <label className="field-label" htmlFor="auth-password">Password</label>
          <input className="text-field" id="auth-password" name="password" type="password" autoComplete={registering ? "new-password" : "current-password"} minLength="8" required />
          <p className="form-error" id="auth-error" role="alert">{error}</p>
          <button className="primary-button auth-submit" id="auth-submit" type="submit" disabled={busy}>{registering ? "Create account" : "Sign in"} <span>→</span></button>
        </form>
      </div>
    </section>
  );
}
