import { useState, type DragEvent } from "react";

/** Makes an element accept dropped files. While off, a drop is ignored rather than opened. */
export function useFileDrop(onFiles: (files: FileList) => void, enabled: boolean) {
  const [dragging, setDragging] = useState(false);
  const hasFiles = (e: DragEvent) => e.dataTransfer.types.includes("Files");
  return {
    dragging: dragging && enabled,
    handlers: {
      onDragOver: (e: DragEvent) => {
        if (!hasFiles(e)) return;
        e.preventDefault();
        e.dataTransfer.dropEffect = enabled ? "copy" : "none";
        setDragging(true);
      },
      onDragLeave: (e: DragEvent) => {
        // Moving onto a child also fires this event.
        if (!e.currentTarget.contains(e.relatedTarget as Node | null)) setDragging(false);
      },
      onDrop: (e: DragEvent) => {
        if (!hasFiles(e)) return;
        e.preventDefault();
        setDragging(false);
        if (enabled) onFiles(e.dataTransfer.files);
      },
    },
  };
}
