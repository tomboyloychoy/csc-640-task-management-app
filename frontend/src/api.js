export const isStaticDemo = window.location.hostname.endsWith(".github.io")
  || new URLSearchParams(window.location.search).has("static");

const storageKey = "tamana.tasks.v1";
const defaultTags = ["School", "Work", "House", "Personal", "Other"];

function staticTasks() {
  const stored = localStorage.getItem(storageKey);
  if (!stored) return [];
  const tasks = JSON.parse(stored);
  if (!Array.isArray(tasks)) throw new Error("Saved tasks in this browser could not be read.");
  return tasks;
}

function staticApi(path, options) {
  const url = new URL(path, window.location.href);
  const method = options.method ?? "GET";
  const taskId = Number(url.pathname.match(/\/api\/tasks\/(\d+)$/)?.[1]);
  const tasks = staticTasks();

  if (url.pathname.endsWith("/api/tags")) {
    return [...new Set([...defaultTags, ...tasks.map((task) => task.tag)])];
  }
  if (!url.pathname.includes("/api/tasks")) throw new Error("This Pages demo route is not available.");
  if (method === "POST") {
    const task = {
      ...JSON.parse(options.body),
      id: Math.max(Date.now(), ...tasks.map((item) => item.id + 1)),
      created_at: new Date().toISOString(),
      completed: false,
    };
    tasks.push(task);
    localStorage.setItem(storageKey, JSON.stringify(tasks));
    return task;
  }
  if (method === "PUT") {
    const index = tasks.findIndex((task) => task.id === taskId);
    if (index < 0) throw new Error("Task not found.");
    tasks[index] = { ...JSON.parse(options.body), id: taskId, created_at: tasks[index].created_at };
    localStorage.setItem(storageKey, JSON.stringify(tasks));
    return tasks[index];
  }
  if (method === "DELETE") {
    const remaining = tasks.filter((task) => task.id !== taskId);
    if (remaining.length === tasks.length) throw new Error("Task not found.");
    localStorage.setItem(storageKey, JSON.stringify(remaining));
    return null;
  }
  return tasks;
}

export async function request(path, options = {}, token = null) {
  if (isStaticDemo) return staticApi(path, options);
  const headers = new Headers(options.headers ?? {});
  headers.set("Content-Type", "application/json");
  if (token && !path.startsWith("/api/auth/")) headers.set("Authorization", `Bearer ${token}`);
  const response = await fetch(path, { ...options, headers });
  if (!response.ok) {
    let message = `Request failed (${response.status}).`;
    try {
      const body = await response.json();
      if (typeof body.detail === "string") message = body.detail;
    } catch (error) {
      if (!(error instanceof SyntaxError)) throw error;
    }
    const error = new Error(message);
    error.status = response.status;
    throw error;
  }
  return response.status === 204 ? null : response.json();
}
