"""GradeLink desktop launcher. Place alongside gradelink.py (Windows)."""
import os
import sys
import traceback
from app_paths import APP_DIR, DATA_DIR, RESOURCE_DIR, FROZEN, VERSION, ensure_data_dir, setup_windows_dpi


def companion_args(mode):
    if mode not in ('usb', 'wifi'):
        raise ValueError('Unknown connection mode')
    return [str(APP_DIR / 'gradelink.py')] + (['--wifi'] if mode == 'wifi' else [])


def launch(mode):
    ensure_data_dir(); os.chdir(APP_DIR)
    sys.path.insert(0, str(APP_DIR))
    sys.argv = companion_args(mode)
    from gradelink import main
    main()


def choose_mode():
    import tkinter as tk
    from tkinter import messagebox
    setup_windows_dpi()
    root = tk.Tk()
    root.title('GradeLink '+VERSION)
    try: root.iconbitmap(default=str(RESOURCE_DIR/'assets'/'gradelink.ico'))
    except tk.TclError: pass
    root.configure(bg='#17191d')
    root.resizable(False, False)
    root.geometry('420x310')
    result = None

    def choose(mode):
        nonlocal result
        result = mode
        root.destroy()

    def action(title, detail, mode):
        button = tk.Button(root, text=title, command=lambda: choose(mode),
                           bg='#efb56b' if mode == 'wifi' else '#30343b',
                           fg='#15171a' if mode == 'wifi' else '#f5f5f5',
                           activebackground='#dca461' if mode == 'wifi' else '#41464f',
                           activeforeground='#15171a' if mode == 'wifi' else '#fff',
                           font=('Segoe UI', 12, 'bold'), relief='flat', bd=0,
                           cursor='hand2', pady=8)
        button.pack(fill='x', padx=24, pady=(9, 0))
        tk.Label(root, text=detail, bg='#17191d', fg='#b9bdc5',
                 font=('Segoe UI', 9)).pack(pady=(4, 0))

    tk.Label(root, text='GradeLink', bg='#17191d', fg='#efb56b',
             font=('Segoe UI', 25, 'bold')).pack(pady=(19, 0))
    tk.Label(root, text='Choose how to connect your phone', bg='#17191d',
             fg='#d6d7da', font=('Segoe UI', 10)).pack(pady=(2, 6))
    action('Connect via Wi-Fi', 'Same local network • no cable or USB debugging', 'wifi')
    action('Connect via USB', 'USB cable • Android debugging', 'usb')
    tk.Label(root, text='Your existing calibration and settings are preserved.',
             bg='#17191d', fg='#9ca2ac', font=('Segoe UI', 9)).pack(pady=(14, 0))
    root.bind('<Escape>', lambda _e: root.destroy())
    if not FROZEN and not (APP_DIR / 'gradelink.py').is_file():
        messagebox.showerror('GradeLink', 'Place this launcher in your existing GradeLink folder, alongside gradelink.py.', parent=root)
        root.destroy()
        return None
    root.mainloop()
    return result


def show_error(exc):
    detail = f'{type(exc).__name__}: {exc}'
    try:
        log = ensure_data_dir() / 'launcher_error.txt'
        log.write_text(traceback.format_exc(), encoding='utf-8')
        detail += '\n\nDetails saved in launcher_error.txt.'
    except OSError:
        pass
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, detail, 'GradeLink could not start', 0x10)
    except Exception:
        if sys.stderr:
            print(detail, file=sys.stderr)


if __name__ == '__main__':
    try:
        selected = choose_mode()
        if selected:
            launch(selected)
    except Exception as exc:
        show_error(exc)
