"""Fixed interactive UAC entry point, stdlib only, independent of user site."""
from pathlib import Path
import json
import os
import sys


def main():
    # -I disables inherited PYTHONPATH and user site. Import only from this
    # trusted DWM installation; no command/module from the request.
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from app.work_access_v032_a15 import is_admin, selected_file_plan
    from app.work_access_v032_a14 import WindowsACL, scan, repair
    from app.work_access_review_v032_a17 import (decode_observations, explain_observations,
                                                inspection_failure, repair_rows)
    import tkinter as tk
    from tkinter import messagebox, scrolledtext
    window = tk.Tk()
    window.withdraw()
    if not is_admin():
        messagebox.showwarning("Work-tilgang", "Administratorrettigheter ble ikke gitt.")
        window.destroy()
        return 2
    try:
        request = json.loads(sys.argv[1])
        if set(request) not in ({"root", "uid", "sources", "relatives"},
                                 {"root", "uid", "sources", "relatives", "observations"}):
            raise ValueError("Ugyldig operasjonsforespørsel.")
        if len(request["relatives"]) > 1:
            raise ValueError("Kun én uttrykkelig valgt fil.")
        relatives = tuple(request["relatives"])
        observations = decode_observations(request.get("observations", []))
        scanner = (lambda r,u,s,b: selected_file_plan(r,u,s,b,relatives)) if relatives else scan
        root, uid, sources = Path(request["root"]), request["uid"], tuple(request["sources"])
        log_dir = Path(os.environ["LOCALAPPDATA"]) / "IKAMR" / "DataWorkflowManager" / "work-access"
    except Exception as exc:
        messagebox.showerror("Work-tilgang", str(exc))
        window.destroy()
        return 2
    try:
        backend = WindowsACL()
        plan = scanner(root, uid, sources, backend)
    except Exception as exc:
        plan = inspection_failure(root, uid, sources, relatives, exc)
    window.title("DWM – autorisert Work-reparasjon")
    window.geometry("1060x740")
    window.deiconify()
    tk.Label(window, text=f"Work: {plan.root}\n{len(plan.candidates)} forslag · {len(plan.errors)} sperrer",
             wraplength=850, justify="left").pack(anchor="w", padx=12, pady=10)
    tk.Label(window, text="Godkjenn kun dersom foreldrenes DACL er riktig depotpolicy. "
             "Ingen eierskifte, Source-endring eller ny kontroll. UAC alene endrer ingenting.",
             wraplength=850, justify="left").pack(anchor="w", padx=12)
    tk.Label(window, text="Opprinnelige tilgangsavvik (ordinær bruker, ikke ny måling som administrator)",
             justify="left").pack(anchor="w", padx=12)
    original = scrolledtext.ScrolledText(window, wrap="word", height=8)
    original.pack(fill="both", expand=True, padx=12, pady=6)
    if observations is None:
        original.insert("end", "Hele listen er beholdt i den ordinære DWM-dialogen. "
                        "Den er for stor for Windows' lokale UAC-forespørsel.")
    elif not observations:
        original.insert("end", "Ingen liste over tidligere avvik ble sendt.")
    else:
        for row in explain_observations(observations, plan):
            original.insert("end", f"{row.status} · {row.object_type} · {row.relative}\n{row.detail.splitlines()[-1]}\n")
    original.configure(state="disabled")
    tk.Label(window, text="Reparasjonsgrunnlag – kontrollert som administrator",
             justify="left").pack(anchor="w", padx=12)
    detail = scrolledtext.ScrolledText(window, wrap="word", height=12)
    detail.pack(fill="both", expand=True, padx=12, pady=10)
    for row in repair_rows(plan):
        detail.insert("end", f"{row.status} · {row.object_type} · {row.name}\n{row.detail}\n\n")
    if plan.errors:
        detail.insert("end", "Reparasjon sperret – ingen endring utført av denne planen.\n")
    detail.configure(state="disabled")
    code = 1
    def apply():
        nonlocal code
        if not messagebox.askyesno("Bekreft tilgangsendring",
                "Jeg har kontrollert forelderpolicy og godkjenner bare de viste objektene. "
                "DACL sikkerhetskopieres. Fortsette?", default="no", parent=window):
            return
        confirm.configure(state="disabled")
        close.configure(state="disabled")
        window.update_idletasks()
        try:
            journal = repair(plan, backend, log_dir, rescan=scanner)
            messagebox.showinfo("Reparasjon fullført",
                                f"Verifisert SHA-256 og DACL.\nJournal: {journal}", parent=window)
            code = 0
        except Exception as exc:
            messagebox.showerror("Reparasjon stoppet", str(exc), parent=window)
            code = 2
        finally:
            window.destroy()
    bar = tk.Frame(window)
    bar.pack(fill="x", padx=12, pady=8)
    close = tk.Button(bar, text="Avbryt", command=window.destroy)
    close.pack(side="right")
    confirm = tk.Button(bar, text="Reparer tilgang", command=apply,
                        state="normal" if plan.candidates and not plan.errors else "disabled")
    confirm.pack(side="right", padx=8)
    window.mainloop()
    return code


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        if sys.platform == "win32":
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, str(exc), "DWM – administratoroperasjon feilet", 0x10)
        sys.exit(2)
