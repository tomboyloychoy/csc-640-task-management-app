import { useEffect, useRef } from "react";

export default function TaskDialog({ dialog, tags, onClose, onSave, error, busy }) {
  const ref = useRef(null);
  useEffect(() => {
    if (dialog && !ref.current.open) ref.current.showModal();
    if (!dialog && ref.current.open) ref.current.close();
  }, [dialog]);

  const task = dialog?.task;
  return (
    <dialog className="task-dialog" id="task-dialog" ref={ref} onClose={onClose}>
      {dialog && (
        <form id="task-form" onSubmit={onSave}>
          <div className="dialog-heading">
            <div><p className="eyebrow">MAKE A LITTLE SPACE</p><h2 id="dialog-title">{task ? "Edit task" : "Add a task"}</h2></div>
            <button className="icon-button close-dialog" type="button" aria-label="Close dialog" onClick={onClose}>×</button>
          </div>
          <label className="field-label" htmlFor="task-title">Task name</label>
          <input className="text-field title-field" id="task-title" name="title" maxLength="160" placeholder="What would you like to get done?" defaultValue={task?.title ?? ""} required autoFocus />
          <label className="field-label" htmlFor="task-description">A few details <span>optional</span></label>
          <textarea className="text-field description-field" id="task-description" name="description" maxLength="1000" placeholder="Add a note or a little context..." rows="3" defaultValue={task?.description ?? ""} />
          <div className="field-row">
            <div className="field-column">
              <label className="field-label" htmlFor="task-tag">Tag</label>
              <input className="text-field" id="task-tag" name="tag" list="tag-options" maxLength="32" placeholder="e.g. School, Work, House" defaultValue={task?.tag ?? dialog.initialTag} />
              <datalist id="tag-options">{tags.map((tag) => <option key={tag} value={tag} />)}</datalist>
            </div>
            <div className="field-column">
              <label className="field-label" htmlFor="task-due-date">Due date <span>optional</span></label>
              <input className="text-field date-field" id="task-due-date" name="due_date" type="date" defaultValue={task?.due_date ?? ""} />
            </div>
          </div>
          <label className="field-label" htmlFor="task-priority">Priority</label>
          <select className="text-field priority-field" id="task-priority" name="priority" defaultValue={task?.priority ?? "normal"}>
            <option value="normal">Normal</option><option value="high">High</option><option value="low">Low</option>
          </select>
          <p className="form-error" id="form-error" role="alert">{error}</p>
          <div className="dialog-actions">
            <button className="secondary-button" type="button" onClick={onClose}>Cancel</button>
            <button className="primary-button" id="save-task-button" type="submit" disabled={busy}>{task ? "Save changes" : "Add task"} <span>→</span></button>
          </div>
        </form>
      )}
    </dialog>
  );
}
