import { useEffect, useRef, useState } from "react";

function DropdownArrow() {
  return (
    <svg className="dropdown-chevron" width="12" height="12" viewBox="0 0 12 12"
      fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M3 4.5 6 7.5 9 4.5" />
    </svg>
  );
}

function TagInput({ tags, initialValue }) {
  const [value, setValue] = useState(initialValue);
  const [filter, setFilter] = useState("");
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const inputRef = useRef(null);
  const listRef = useRef(null);
  const matches = tags.filter((tag) => tag.toLocaleLowerCase().includes(filter.trim().toLocaleLowerCase()));
  const showing = open && matches.length > 0;

  useEffect(() => {
    if (showing) listRef.current.scrollIntoView({ block: "nearest" });
  }, [showing]);

  useEffect(() => {
    if (showing && active >= 0) {
      document.getElementById(`tag-option-${active}`)?.scrollIntoView({ block: "nearest" });
    }
  }, [active, showing]);

  function choose(tag) {
    setValue(tag);
    setFilter("");
    setOpen(false);
    setActive(-1);
    inputRef.current.focus();
  }

  function handleKeyDown(event) {
    if (event.key === "Escape" && showing) {
      event.preventDefault();
      event.stopPropagation();
      setOpen(false);
      setActive(-1);
    } else if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      const options = open ? matches : tags;
      if (!options.length) return;
      event.preventDefault();
      if (!open) setFilter("");
      setOpen(true);
      setActive((current) => {
        if (event.key === "ArrowDown") return current < options.length - 1 ? current + 1 : 0;
        return current > 0 ? current - 1 : options.length - 1;
      });
    } else if (event.key === "Enter" && showing && active >= 0) {
      event.preventDefault();
      choose(matches[active]);
    }
  }

  return (
    <div className="tag-combobox" onBlur={(event) => {
      if (!event.currentTarget.contains(event.relatedTarget)) {
        setOpen(false);
        setActive(-1);
      }
    }}>
      <div className="tag-input-wrap">
        <input ref={inputRef} className="text-field" id="task-tag" name="tag" maxLength="32"
          placeholder="e.g. School, Work, House" value={value} role="combobox" aria-autocomplete="list"
          aria-expanded={showing} aria-controls={showing ? "tag-options" : undefined}
          aria-activedescendant={showing && active >= 0 ? `tag-option-${active}` : undefined}
          onFocus={() => { setFilter(""); setOpen(true); }}
          onClick={() => { if (!open) { setFilter(""); setOpen(true); } }}
          onChange={(event) => { setValue(event.target.value); setFilter(event.target.value); setOpen(true); setActive(-1); }}
          onKeyDown={handleKeyDown} />
        <button className="tag-toggle" type="button" aria-label={showing ? "Hide tag suggestions" : "Show tag suggestions"} aria-expanded={showing}
          onPointerDown={(event) => event.preventDefault()}
          onClick={() => { inputRef.current.focus(); setFilter(""); setOpen(!showing); setActive(-1); }}>
          <DropdownArrow />
        </button>
      </div>
      {showing && <ul className="tag-options" id="tag-options" ref={listRef} role="listbox" aria-label="Tag suggestions">
        {matches.map((tag, index) => <li className={index === active ? "is-active" : ""} id={`tag-option-${index}`} role="option"
          aria-selected={index === active} key={tag} onPointerDown={(event) => event.preventDefault()} onClick={() => choose(tag)}>{tag}</li>)}
      </ul>}
    </div>
  );
}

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
              <TagInput tags={tags} initialValue={task?.tag ?? dialog.initialTag} />
            </div>
            <div className="field-column">
              <label className="field-label" htmlFor="task-due-date">Due date <span>optional</span></label>
              <input className="text-field date-field" id="task-due-date" name="due_date" type="date" defaultValue={task?.due_date ?? ""} />
            </div>
          </div>
          <label className="field-label" htmlFor="task-priority">Priority</label>
          <div className="priority-wrap">
            <select className="text-field priority-field" id="task-priority" name="priority" defaultValue={task?.priority ?? "normal"}>
              <option value="normal">Normal</option><option value="high">High</option><option value="low">Low</option>
            </select>
            <DropdownArrow />
          </div>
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
