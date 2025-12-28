import os
import threading
import customtkinter as ctk
from tkinter import filedialog, messagebox
from glob import glob
from converter import Converter

ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("eBook to PDF Converter")
        self.geometry("800x600")

        self.converter = Converter()
        self.file_list = []
        self.destination_folder = None
        
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Header / Control Area
        self.control_frame = ctk.CTkFrame(self)
        self.control_frame.grid(row=0, column=0, padx=20, pady=10, sticky="ew")
        
        self.label_title = ctk.CTkLabel(self.control_frame, text="Batch eBook Converter", font=ctk.CTkFont(size=20, weight="bold"))
        self.label_title.pack(side="left", padx=10, pady=10)

        self.btn_browse = ctk.CTkButton(self.control_frame, text="Select Folder", command=self.select_folder)
        self.btn_browse.pack(side="right", padx=5, pady=10)

        self.btn_browse_file = ctk.CTkButton(self.control_frame, text="Select File", command=self.select_file)
        self.btn_browse_file.pack(side="right", padx=5, pady=10)

        self.btn_destination = ctk.CTkButton(self.control_frame, text="Set Output Dir", command=self.select_destination)
        self.btn_destination.pack(side="right", padx=5, pady=10)
        
        self.lbl_destination = ctk.CTkLabel(self.control_frame, text="Output: Default", text_color="gray", font=ctk.CTkFont(size=10))
        self.lbl_destination.pack(side="right", padx=5, pady=10)

        # File List Area
        self.scrollable_frame = ctk.CTkScrollableFrame(self, label_text="Files Found")
        self.scrollable_frame.grid(row=1, column=0, padx=20, pady=10, sticky="nsew")
        self.scrollable_frame.grid_columnconfigure(1, weight=1) # Filename expands

        # Bottom Area
        self.bottom_frame = ctk.CTkFrame(self)
        self.bottom_frame.grid(row=2, column=0, padx=20, pady=10, sticky="ew")

        self.btn_convert = ctk.CTkButton(self.bottom_frame, text="Convert All", command=self.start_conversion, state="disabled")
        self.btn_convert.pack(side="right", padx=10, pady=10)

        self.btn_stop = ctk.CTkButton(self.bottom_frame, text="Stop", command=self.stop_conversion, state="disabled", fg_color="red", hover_color="darkred")
        self.btn_stop.pack(side="right", padx=10, pady=10)

        self.btn_exit = ctk.CTkButton(self.bottom_frame, text="Exit", command=self.exit_app, fg_color="gray", hover_color="darkgray")
        self.btn_exit.pack(side="left", padx=10, pady=10)
        
        self.progress_bar = ctk.CTkProgressBar(self.bottom_frame)
        self.progress_bar.set(0)
        self.progress_bar.pack(side="left", padx=10, pady=15, fill="x", expand=True)

        self.status_label = ctk.CTkLabel(self.bottom_frame, text="Ready")
        self.status_label.pack(side="left", padx=10)

        self.stop_event = threading.Event()

    def select_folder(self):
        folder_selected = filedialog.askdirectory()
        if folder_selected:
            self.load_files(folder_selected)

    def select_file(self):
        file_selected = filedialog.askopenfilename(filetypes=[("eBook Files", "*.epub *.mobi")])
        if file_selected:
            self.populate_file_list([file_selected])

    def select_destination(self):
        folder = filedialog.askdirectory()
        if folder:
            self.destination_folder = folder
            self.lbl_destination.configure(text=f"Output: {os.path.basename(folder) if len(folder) < 20 else '...'+folder[-15:]}")
        else:
            self.destination_folder = None
            self.lbl_destination.configure(text="Output: Default")

    def load_files(self, folder):
        files_found = []
        types = ('*.epub', '*.mobi')
        for t in types:
            files_found.extend(glob(os.path.join(folder, t)))
        
        self.populate_file_list(files_found)

    def populate_file_list(self, files_found):
        # Clear existing
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()
        self.file_list = []

        if not files_found:
             messagebox.showinfo("No files", "No .epub or .mobi files found.")
             self.btn_convert.configure(state="disabled")
             return

        # Populate UI
        for i, file_path in enumerate(files_found):
            filename = os.path.basename(file_path)
            
            # Icon/Type label
            lbl_type = ctk.CTkLabel(self.scrollable_frame, text=filename.split('.')[-1].upper(), width=50)
            lbl_type.grid(row=i, column=0, padx=5, pady=5)
            
            # Filename
            lbl_name = ctk.CTkLabel(self.scrollable_frame, text=filename, anchor="w")
            lbl_name.grid(row=i, column=1, padx=5, pady=5, sticky="ew")
            
            # Status
            lbl_status = ctk.CTkLabel(self.scrollable_frame, text="Pending", text_color="gray")
            lbl_status.grid(row=i, column=2, padx=5, pady=5)
            
            self.file_list.append({
                "path": file_path,
                "status_label": lbl_status,
                "name": filename
            })

        self.btn_convert.configure(state="normal")
        self.status_label.configure(text=f"Found {len(files_found)} files.")

    def start_conversion(self):
        if not self.file_list:
            return
        
        self.stop_event.clear()
        self.btn_convert.configure(state="disabled")
        self.btn_browse.configure(state="disabled")
        self.btn_browse_file.configure(state="disabled")
        self.btn_destination.configure(state="disabled")
        self.btn_stop.configure(state="normal")
        
        # Start thread
        threading.Thread(target=self.run_conversion_thread, daemon=True).start()

    def stop_conversion(self):
        self.stop_event.set()
        self.status_label.configure(text="Stopping...", text_color="red")
        self.btn_stop.configure(state="disabled")

    def exit_app(self):
        self.stop_conversion()
        self.destroy()

    def run_conversion_thread(self):
        total = len(self.file_list)
        success_count = 0
        
        for i, item in enumerate(self.file_list):
            if self.stop_event.is_set():
                break
            
            # Skip if already done
            if item["status_label"].cget("text") == "Done":
                continue

            input_path = item["path"]
            item["status_label"].configure(text="Converting...", text_color="orange")
            
            # Determine output path
            filename_base = os.path.splitext(os.path.basename(input_path))[0]
            if self.destination_folder:
                 output_dir = self.destination_folder
            else:
                 output_dir = os.path.dirname(input_path)
            
            output_path = os.path.join(output_dir, filename_base + ".pdf")
            
            # Update progress status text
            self.status_label.configure(text=f"Converting {i+1}/{total}: {item['name']}")
            
            # Call converter
            if input_path.lower().endswith(".epub"):
                success, msg = self.converter.convert_epub_to_pdf(input_path, output_path)
            elif input_path.lower().endswith(".mobi"):
                success, msg = self.converter.convert_mobi_to_pdf(input_path, output_path)
            else:
                success, msg = False, "Unknown format"
            
            if self.stop_event.is_set():
                item["status_label"].configure(text="Stopped", text_color="gray")
                break

            # Update UI based on result
            if success:
                item["status_label"].configure(text="Done", text_color="green")
                success_count += 1
            else:
                 item["status_label"].configure(text="Failed", text_color="red")
                 print(f"Error converting {item['name']}: {msg}")

            # Update progress bar
            progress = (i + 1) / total
            self.progress_bar.set(progress)

        if self.stop_event.is_set():
             self.status_label.configure(text="Stopped by user.", text_color="red")
        else:
             self.status_label.configure(text=f"Completed. {success_count}/{total} successful.", text_color="black")
        
        self.btn_convert.configure(state="normal")
        self.btn_browse.configure(state="normal")
        self.btn_browse_file.configure(state="normal")
        self.btn_destination.configure(state="normal")
        self.btn_stop.configure(state="disabled")
        self.progress_bar.set(0)

if __name__ == "__main__":
    app = App()
    app.mainloop()
