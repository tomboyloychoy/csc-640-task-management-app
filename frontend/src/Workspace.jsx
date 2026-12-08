import { Brand } from "./AuthScreen.jsx";

const views = [
  { status: "all", label: "All tasks", icon: "◫", iconClass: "all-icon" },
  { status: "active", label: "To do", icon: "◷", iconClass: "active-icon" },
  { status: "completed", label: "Completed", icon: "✓", iconClass: "completed-icon" },
];

function tagColor(tag) {
  const color = tag.toLowerCase();
  return ["school", "work", "house", "personal", "other"].includes(color) ? color : "custom";
}

function formatDueDate(value) {
  const due = new Date(`${value}T00:00:00`);
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const tomorrow = new Date(today);
  tomorrow.setDate(today.getDate() + 1);
  if (due.getTime() === today.getTime()) return "Today";
  if (due.getTime() === tomorrow.getTime()) return "Tomorrow";
  return new Intl.DateTimeFormat(undefined, { month: "short", day: "numeric" }).format(due);
}

function TaskRow({ task, onToggle, onEdit, onDelete }) {
  const overdue = task.due_date && new Date(`${task.due_date}T00:00:00`) < new Date(new Date().toDateString());
  return (
    <article className={`task-row${task.completed ? " is-completed" : ""}`} data-task-id={task.id}>
      <button className="task-check" type="button" role="checkbox" aria-checked={task.completed} aria-label={`${task.completed ? "Mark incomplete" : "Mark complete"}: ${task.title}`} onClick={() => onToggle(task)}>{task.completed ? "✓" : ""}</button>
      <div className="task-copy"><p className="task-name">{task.title}</p>{task.description && <p className="task-description">{task.description}</p>}</div>
      <div className="task-meta">
        <span className="task-tag" data-tag-color={tagColor(task.tag)}>{task.tag}</span>
        {task.due_date && <span className={`task-due${overdue && !task.completed ? " is-overdue" : ""}`}>{formatDueDate(task.due_date)}</span>}
        <span className="task-priority" data-priority={task.priority}><span className="priority-dot"></span>{task.priority}</span>
        <div className="task-actions">
          <button className="task-action edit-task" type="button" aria-label={`Edit ${task.title}`} title="Edit task" onClick={() => onEdit(task)}>✎</button>
          <button className="task-action delete delete-task" type="button" aria-label={`Delete ${task.title}`} title="Delete task" onClick={() => onDelete(task)}>×</button>
        </div>
      </div>
    </article>
  );
}

export default function Workspace({
  visible, user, staticDemo, tasks, visibleTasks, tags, status, tag, query, sort, error,
  onView, onSearch, onSort, onAdd, onAddTag, onSignOut, onToggle, onEdit, onDelete, searchRef,
}) {
  const active = tasks.filter((task) => !task.completed).length;
  const completed = tasks.length - active;
  const counts = { all: tasks.length, active, completed };
  const title = tag || views.find((view) => view.status === status).label;
  const hasFilter = Boolean(tag || query.trim());
  const emptyTitle = error ? "We couldn’t load your tasks." : hasFilter ? "No tasks found." : status === "completed" ? "Nothing checked off yet." : "A little breathing room.";
  const emptyCopy = error || (hasFilter ? "Try another search or choose a different tag." : status === "completed" ? "Your finished tasks will find a home here." : "Nothing here just yet. Add a task when you’re ready.");
  const today = new Intl.DateTimeFormat(undefined, { weekday: "short", month: "short", day: "numeric" }).format(new Date());
  return (
    <div className="app-shell" id="app-shell" hidden={!visible}>
      <aside className="sidebar">
        <Brand />
        <button className="new-task-button" id="new-task-button" type="button" onClick={() => onAdd()}><span className="plus-icon" aria-hidden="true">+</span><span>New task</span><span className="shortcut">N</span></button>
        <nav className="primary-nav" aria-label="Task views">
          <p className="nav-label">WORKSPACE</p>
          {views.map((view) => <button key={view.status} className={`nav-item${status === view.status && !tag ? " is-active" : ""}`} data-status={view.status} type="button" onClick={() => onView(view.status, null)}>
            <span className={`nav-icon ${view.iconClass}`} aria-hidden="true">{view.icon}</span><span>{view.label}</span><span className="nav-count" id={`${view.status}-count`}>{counts[view.status]}</span>
          </button>)}
        </nav>
        <section className="tag-section" aria-labelledby="tag-heading">
          <div className="section-heading"><p className="nav-label" id="tag-heading">YOUR TAGS</p><button className="icon-button add-tag-button" type="button" aria-label="Create a task with a new tag" onClick={onAddTag}>+</button></div>
          <div className="tag-nav" id="tag-nav">{tags.map((item) => <button key={item} className={`nav-item${tag === item ? " is-active" : ""}`} data-tag={item} type="button" onClick={() => onView("all", item)}><span className="tag-dot" data-tag-color={tagColor(item)}></span><span>{item}</span></button>)}</div>
        </section>
        <div className="sidebar-footer">
          <div className="avatar" id="user-avatar">{user?.display_name.charAt(0).toUpperCase() ?? "T"}</div>
          <div className="profile-copy"><strong id="user-name">{user?.display_name ?? "Your space"}</strong><span id="user-username">{user?.username ?? "Personal workspace"}</span></div>
          <button className="sign-out-button" id="sign-out-button" type="button" aria-label="Sign out" title="Sign out" hidden={staticDemo} onClick={onSignOut}>↪</button>
        </div>
      </aside>
      <main className="main-content">
        <header className="topbar"><div className="breadcrumb"><span>Workspace</span><span className="breadcrumb-slash">/</span><strong id="breadcrumb-current">{title}</strong></div><div className="topbar-actions"><span className="today-label" id="today-label">{today}</span><button className="icon-button search-shortcut" type="button" aria-label="Focus task search" onClick={() => searchRef.current.focus()}>⌕</button></div></header>
        <section className="page-intro"><div><p className="eyebrow"><span className="eyebrow-dot"></span> A LITTLE MORE CLARITY</p><h1 id="page-title">{title}<span className="title-period">.</span></h1><p className="intro-copy">A clear mind starts with a clear plan.</p></div><button className="primary-button intro-add" type="button" onClick={() => onAdd()}><span>+</span> Add a task</button></section>
        <section className="summary-grid" aria-label="Task summary">
          <article className="summary-card"><div className="summary-icon violet" aria-hidden="true">◷</div><div><span className="summary-label">Still to do</span><strong id="summary-active">{active}</strong><span className="summary-note">tasks on your list</span></div></article>
          <article className="summary-card"><div className="summary-icon green" aria-hidden="true">✓</div><div><span className="summary-label">Finished</span><strong id="summary-completed">{completed}</strong><span className="summary-note">things you got done</span></div></article>
          <article className="summary-card focus-card"><div className="focus-sparkle" aria-hidden="true">✳</div><div><span className="summary-label">A gentle reminder</span><strong>One thing at a time.</strong><span className="summary-note">You’re doing just fine.</span></div></article>
        </section>
        <section className="tasks-panel" aria-labelledby="list-heading">
          <div className="list-header"><div className="list-title-group"><h2 id="list-heading">{title}</h2><span className="task-total" id="visible-count">{visibleTasks.length}</span></div>
            <div className="list-controls"><label className="search-box"><span aria-hidden="true">⌕</span><input id="task-search" ref={searchRef} type="search" placeholder="Search tasks..." aria-label="Search tasks" value={query} onChange={(event) => onSearch(event.target.value)} /><kbd>/</kbd></label><label className="sort-control"><span aria-hidden="true">☷</span><select id="sort-select" aria-label="Sort tasks" value={sort} onChange={(event) => onSort(event.target.value)}><option value="due">Due date</option><option value="newest">Recently added</option><option value="priority">Priority</option></select></label></div>
          </div>
          <div className="task-list" id="task-list" aria-live="polite">{visibleTasks.map((task) => <TaskRow key={task.id} task={task} onToggle={onToggle} onEdit={onEdit} onDelete={onDelete} />)}</div>
          <div className="empty-state" id="empty-state" hidden={visibleTasks.length > 0 && !error}><div className="empty-illustration" aria-hidden="true"><span>✓</span></div><h3 id="empty-title">{emptyTitle}</h3><p id="empty-copy">{emptyCopy}</p><button className="text-button" type="button" onClick={() => onAdd()}>Create your first task <span>→</span></button></div>
          <div className="list-footer"><span className="footer-flower" aria-hidden="true">✳</span> Small steps still move you forward.</div>
        </section>
      </main>
    </div>
  );
}
