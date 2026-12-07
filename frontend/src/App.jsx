import { useEffect, useMemo, useRef, useState } from "react";
import AuthScreen from "./AuthScreen.jsx";
import TaskDialog from "./TaskDialog.jsx";
import Workspace from "./Workspace.jsx";
import { isStaticDemo, request } from "./api.js";

const tokenStorageKey = "tamana.access_token";

export default function App() {
  const sessionRef = useRef(localStorage.getItem(tokenStorageKey));
  const searchRef = useRef(null);
  const toastTimer = useRef(null);
  const [user, setUser] = useState(null);
  const [visible, setVisible] = useState(false);
  const [authMode, setAuthMode] = useState(window.location.hash === "#register" ? "register" : "login");
  const [authError, setAuthError] = useState("");
  const [authBusy, setAuthBusy] = useState(false);
  const [tasks, setTasks] = useState([]);
  const [tags, setTags] = useState([]);
  const [status, setStatus] = useState("all");
  const [tag, setTag] = useState(null);
  const [query, setQuery] = useState("");
  const [sort, setSort] = useState("due");
  const [dialog, setDialog] = useState(null);
  const [formError, setFormError] = useState("");
  const [busy, setBusy] = useState(false);
  const [loadError, setLoadError] = useState("");
  const [toast, setToast] = useState("");

  function signOut(message = "") {
    sessionRef.current = null;
    localStorage.removeItem(tokenStorageKey);
    setUser(null);
    setVisible(false);
    setTasks([]);
    setTags([]);
    setStatus("all");
    setTag(null);
    setQuery("");
    setDialog(null);
    setAuthMode("login");
    setAuthError(message);
    setLoadError("");
  }

  async function api(path, options = {}) {
    const token = sessionRef.current;
    try {
      const result = await request(path, options, token);
      if (!isStaticDemo && token !== sessionRef.current) throw new Error("The session changed. Please try again.");
      return result;
    } catch (error) {
      if (!isStaticDemo && token && token === sessionRef.current && error.status === 401 && !path.startsWith("/api/auth/")) {
        signOut("Your session has expired. Please sign in again.");
        error.sessionExpired = true;
      }
      throw error;
    }
  }

  function notify(message) {
    clearTimeout(toastTimer.current);
    setToast(message);
    toastTimer.current = setTimeout(() => setToast(""), 2800);
  }

  async function refresh() {
    const [newTasks, newTags] = await Promise.all([api("/api/tasks"), api("/api/tags")]);
    setTasks(newTasks);
    setTags(newTags);
    setLoadError("");
  }

  useEffect(() => {
    async function initialize() {
      if (!isStaticDemo && !sessionRef.current) return;
      try {
        if (!isStaticDemo) setUser(await api("/api/users/me"));
        await refresh();
        setVisible(true);
      } catch (error) {
        if (isStaticDemo) {
          setVisible(true);
          setLoadError(error.message);
          notify(`Tamana couldn’t start: ${error.message}`);
        } else {
          setAuthError(error.status === 401 ? "Your session has expired. Please sign in again." : error.message);
        }
      }
    }
    initialize();
    return () => clearTimeout(toastTimer.current);
  }, []);

  useEffect(() => {
    function onKeyDown(event) {
      if (!visible || dialog || ["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement.tagName)) return;
      if (event.key === "/") {
        event.preventDefault();
        searchRef.current.focus();
      } else if (event.key.toLowerCase() === "n") {
        event.preventDefault();
        openDialog();
      }
    }
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [visible, dialog]);

  const visibleTasks = useMemo(() => {
    const term = query.trim().toLocaleLowerCase();
    const filtered = tasks.filter((task) => {
      if (status === "active" && task.completed) return false;
      if (status === "completed" && !task.completed) return false;
      if (tag && task.tag.toLocaleLowerCase() !== tag.toLocaleLowerCase()) return false;
      return !term || `${task.title} ${task.description}`.toLocaleLowerCase().includes(term);
    });
    const rank = { high: 0, normal: 1, low: 2 };
    return filtered.sort((a, b) => {
      if (sort === "newest") return b.created_at.localeCompare(a.created_at);
      if (sort === "priority") return rank[a.priority] - rank[b.priority] || a.title.localeCompare(b.title);
      if (!a.due_date && !b.due_date) return b.created_at.localeCompare(a.created_at);
      if (!a.due_date) return 1;
      if (!b.due_date) return -1;
      return a.due_date.localeCompare(b.due_date);
    });
  }, [tasks, status, tag, query, sort]);

  async function submitAuth(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const fields = new FormData(form);
    const credentials = { username: fields.get("username").trim(), password: fields.get("password") };
    setAuthBusy(true);
    setAuthError("");
    try {
      if (authMode === "register") {
        await api("/api/auth/register", {
          method: "POST",
          body: JSON.stringify({ ...credentials, display_name: fields.get("display_name").trim() }),
        });
      }
      const result = await api("/api/auth/login", { method: "POST", body: JSON.stringify(credentials) });
      sessionRef.current = result.access_token;
      localStorage.setItem(tokenStorageKey, result.access_token);
      setUser(await api("/api/users/me"));
      await refresh();
      form.reset();
      setVisible(true);
    } catch (error) {
      setAuthError(error.sessionExpired ? "Your session has expired. Please sign in again." : error.message);
    } finally {
      setAuthBusy(false);
    }
  }

  function openDialog(task = null, initialTag = "") {
    if (!isStaticDemo && !sessionRef.current) {
      signOut("Please sign in to continue.");
      return;
    }
    setFormError("");
    setDialog({ task, initialTag });
  }

  async function saveTask(event) {
    event.preventDefault();
    const task = Object.fromEntries(new FormData(event.currentTarget).entries());
    task.tag = task.tag.trim() || "Personal";
    task.due_date = task.due_date || null;
    const editing = dialog.task;
    setBusy(true);
    setFormError("");
    let saved = false;
    try {
      await api(editing ? `/api/tasks/${editing.id}` : "/api/tasks", {
        method: editing ? "PUT" : "POST",
        body: JSON.stringify({ ...task, completed: editing?.completed ?? false }),
      });
      saved = true;
      setDialog(null);
      await refresh();
      notify(editing ? "Task updated." : "Task added.");
    } catch (error) {
      if (saved) {
        setLoadError(error.message);
        notify(`Task saved, but the list could not be refreshed: ${error.message}`);
      } else {
        setFormError(error.message);
      }
    } finally {
      setBusy(false);
    }
  }

  async function toggleTask(task) {
    try {
      await api(`/api/tasks/${task.id}`, { method: "PUT", body: JSON.stringify({ ...task, completed: !task.completed }) });
      await refresh();
    } catch (error) {
      notify(error.message);
    }
  }

  async function deleteTask(task) {
    if (!window.confirm(`Delete “${task.title}”? This can’t be undone.`)) return;
    try {
      await api(`/api/tasks/${task.id}`, { method: "DELETE" });
      await refresh();
      notify("Task deleted.");
    } catch (error) {
      notify(error.message);
    }
  }

  function addTag() {
    const name = window.prompt("Name your new tag:");
    if (name?.trim()) openDialog(null, name.trim().slice(0, 32));
  }

  return (
    <>
      <AuthScreen visible={!visible && !isStaticDemo} mode={authMode} onModeChange={(mode) => { setAuthMode(mode); setAuthError(""); }} onSubmit={submitAuth} error={authError} busy={authBusy} />
      <Workspace visible={visible} user={user} staticDemo={isStaticDemo} tasks={tasks} visibleTasks={visibleTasks} tags={tags} status={status} tag={tag} query={query} sort={sort} error={loadError}
        onView={(newStatus, newTag) => { setStatus(newStatus); setTag(newTag); }} onSearch={setQuery} onSort={setSort} onAdd={openDialog} onAddTag={addTag} onSignOut={() => signOut()} onToggle={toggleTask} onEdit={openDialog} onDelete={deleteTask} searchRef={searchRef} />
      <div className={`toast${toast ? " is-visible" : ""}`} id="toast" role="status" aria-live="polite">{toast}</div>
      <TaskDialog dialog={dialog} tags={tags} onClose={() => setDialog(null)} onSave={saveTask} error={formError} busy={busy} />
    </>
  );
}
