from tkinter import *
from tkinter import messagebox
from tkinter import filedialog   # pentru dialogul de salvare fisier
import time
from tkinter import BooleanVar
from tkinter import simpledialog   # pentru ferestre de input la editare


# beep pe Windows
try:
    import winsound     # incercam sa importam modulul winsound (exista doar pe Windows)
    HAS_BEEP = True     # daca importul reuseste, setam indicatorul ca putem folosi winsound.Beep
except Exception:
    HAS_BEEP = False    # daca apare eroare la import, inseamna ca nu avem winsound (ex: Linux)

try:
    from openpyxl import Workbook
    HAS_OPENPYXL = True
except Exception as e:
    HAS_OPENPYXL = False
    import traceback
    traceback.print_exc()

# flag global pentru sunet
sound_enabled = True    # va fi controlat dintr-un Checkbutton "Sunet activ"

# lista in care salvam istoricul simularii: (timp, distanta, stare)
log_entries = []

last_zone = None
suppress_log = False

def bip_o_data(freq=1200, dur=60):
    """
    Functie ajutatoare care face un singur bip cu o anumita frecventa si durata
    """
    global sound_enabled

    # daca utilizatorul a dezactivat sunetul, iesim direct
    if not sound_enabled:
        return

    if HAS_BEEP:  # daca avem suport winsound...
        try:
            winsound.Beep(freq, dur)  # redam un sunet la frecventa 'freq' Hz, timp de 'dur' milisecunde
        except Exception:
            pass                      # daca apare vreo eroare, o ignoram
    else:
        # daca nu avem winsound, incercam varianta generica de bip din Tkinter
        try:
            root.bell()               # produce un sunet simplu
        except:
            pass                      # daca nici asta nu merge, ignoram


#stil modern pentru butoane
def style_button(btn, color="#0078D7"):
    btn.config(
        bg=color,               # culoarea fundalului
        fg="white",             # culoarea textului
        activebackground=color, # culoare când este apăsat
        activeforeground="white",
        relief="flat",          # fără margini vechi
        bd=0,                   # border 0 = design modern
        padx=14, pady=6,        # padding pentru buton mai aerisit
        font=("Segoe UI", 10, "bold")  # font modern
    )


# cream fereastra principala Tkinter
root = Tk()                                                # initializam obiectul principal al aplicatiei
root.title("Simulator Senzor de Parcare")                  # setam titlul ferestrei
root.geometry('520x780')                                   # putin mai inalta pentru controale noi
root.configure(bg="#f4f4f4")                               # setam culoarea de fundal a ferestrei

# facem coloanele stabile (sa nu se recalculeze la schimbarea temei)
root.grid_columnconfigure(0, weight=1, uniform="col")
root.grid_columnconfigure(1, weight=1, uniform="col")
root.grid_columnconfigure(2, weight=1, uniform="col")


#MENIU SUS
def iesire():
    root.destroy()


def reseteaza_meniu():
    reseteaza()


menubar = Menu(root)
menu_fisier = Menu(menubar, tearoff=0)
menu_fisier.add_command(label="Reset", command=reseteaza_meniu)

# optiuni noi pentru salvare (ADAUGAT)
menu_fisier.add_command(label="Salveaza TXT", command=lambda: salveaza_txt())
menu_fisier.add_command(label="Salveaza XLSX", command=lambda: salveaza_xlsx())

menu_fisier.add_separator()
menu_fisier.add_command(label="Ieșire", command=iesire)
menubar.add_cascade(label="Fișier", menu=menu_fisier)

menu_ajutor = Menu(menubar, tearoff=0)
# arata_about este definita mai jos, dar putem face binding-ul si acum
menu_ajutor.add_command(label="About", command=lambda: arata_about())
menubar.add_cascade(label="Ajutor", menu=menu_ajutor)

root.config(menu=menubar)

# Titlu
lbl_title = Label(root,                                    # cream un widget Label in fereastra root
                  text="🚘 Simulator Senzor de Parcare",   # textul afisat in label
                  font=("Segoe UI", 15, "bold"),           # fontul (nume, marime, stil)
                  bg="#f4f4f4",                            # culoarea de fundal a labelului
                  fg="#222")                               # culoarea textului
lbl_title.grid(column=0, row=0, columnspan=3, pady=(10, 6))  # pozitionam labelul in grid (rind 0, coloana 0-2)

# Canvas pentru LED-uri
canvas = Canvas(root,                                      # cream un canvas in care desenam forme (LED-urile)
                width=320, height=140,                     # dimensiunea canvas-ului
                bg="white",                                # fundal alb
                highlightthickness=1,                      # grosimea conturului canvas-ului
                highlightbackground="#999")                # culoarea conturului
canvas.grid(column=0, row=1, columnspan=3, padx=10, pady=8, sticky="n")  # pozitionam canvas-ul in grid

# LED-uri (initial gri) - desene ovale care mimeaza LED-uri
led_green = canvas.create_oval(30, 50, 90, 110, fill="grey", outline="")    # LED verde, initial gri
led_yellow = canvas.create_oval(130, 50, 190, 110, fill="grey", outline="") # LED galben, initial gri
led_red   = canvas.create_oval(230, 50, 290, 110, fill="grey", outline="")  # LED rosu, initial gri

# Eticheta stare (text care descrie starea senzorului)
lbl_status = Label(root,
                   text="Stare: —",                       # text initial
                   font=("Segoe UI", 12, "bold"),
                   bg="#f4f4f4")
lbl_status.grid(column=0, row=2, columnspan=3, pady=(6, 4))  # pozitionare in grid

# Text de explicare pentru slider-ul de distanta
Label(root,
      text="Distanta fata de obstacol (cm):",             # textul afisat
      font=("Segoe UI", 10),
      bg="#f4f4f4").grid(column=0, row=3, columnspan=3, pady=(8, 2))

# Variabila pentru distanta (legata de slider)
dist_var = DoubleVar(value=100.0)                         # variabila Tkinter care retine o valoare float (cm)

# Slider (Scale) pentru a simula distanta fata de obstacol
scale = Scale(root,
              from_=0, to=100,                            # intervalul sliderului (0 - 100 cm)
              orient=HORIZONTAL,                          # orientare orizontala
              length=360,                                 # lungimea sliderului in pixeli
              variable=dist_var,                          # legam sliderul de variabila dist_var
              bg="#f4f4f4",
              highlightthickness=0,
              troughcolor="#ddd",                         # culoarea fundalului canalului sliderului
              sliderrelief="flat",                        # stilul butonului sliderului
              fg="#333")
scale.grid(column=0, row=4, columnspan=3, padx=10)        # pozitionam sliderul

# Eticheta pentru valoarea numerica a distantei
lbl_value = Label(root,
                  text="100 cm",                          # text initial, corespunde valorii initiale din dist_var
                  font=("Segoe UI", 11, "bold"),
                  bg="#f4f4f4")
lbl_value.grid(column=0, row=5, columnspan=3, pady=(6, 6))

#INTRODUCERE MANUALA DATE (Entry + Buton)
manual_frame = Frame(root, bg="#f4f4f4")
manual_frame.grid(row=6, column=0, columnspan=3, pady=(0, 8))

Label(manual_frame,
      text="Introdu distanța (cm):",
      font=("Segoe UI", 10),
      bg="#f4f4f4").grid(row=0, column=0, padx=(0, 8))

entry_dist = Entry(manual_frame, width=10, font=("Segoe UI", 10))
entry_dist.grid(row=0, column=1, padx=(0, 8))

btn_add = Button(manual_frame, text="➕ Adaugă citire", command=lambda: adauga_citire_manuala())
style_button(btn_add, "#3498db")
btn_add.grid(row=0, column=2)

# === CAUTARE IN ISTORIC ===
search_frame = Frame(root, bg="#f4f4f4")
search_frame.grid(row=7, column=0, columnspan=3, pady=(0, 8))

Label(
    search_frame,
    text="Caută în istoric:",
    font=("Segoe UI", 10),
    bg="#f4f4f4"
).grid(row=0, column=0, padx=(0, 8))

entry_search = Entry(search_frame, width=18, font=("Segoe UI", 10))
entry_search.grid(row=0, column=1, padx=(0, 8))

btn_search = Button(
    search_frame,
    text="🔎 Caută",
    command=lambda: cauta_in_istoric()       #creeaza o functie mica, anonima, care nu se executa imediat
)
style_button(btn_search, "#16a085")
btn_search.grid(row=0, column=2)

def reseteaza_leduri():
    """
    Stingem toate LED-urile (le facem gri)
    """
    canvas.itemconfig(led_green, fill="grey")   # setam LED-ul verde pe gri
    canvas.itemconfig(led_yellow, fill="grey")  # setam LED-ul galben pe gri
    canvas.itemconfig(led_red,   fill="grey")   # setam LED-ul rosu pe gri


# variabila globala pentru palpairea ledului rosu
led_on = True   # retine daca ledul rosu este in stare "aprins" sau "stins" (pentru animatie)


def anima_led_rosu():
    """
    LED-ul rosu palpaie lent cand distanta este in zona de pericol (<= 30 cm).
    """
    global led_on                       # folosim variabila globala led_on
    d = dist_var.get()                  # citim valoarea curenta a distantei din slider

    if d <= 30:                         # daca suntem in zona de pericol
        led_on = not led_on             # inversam starea LED-ului (aprins/stins)
        color = "red" if led_on else "#ffcccc"  # daca led_on e True, culoare rosu; altfel rosu deschis
        canvas.itemconfig(led_red, fill=color)  # actualizam culoarea LED-ului rosu in canvas
        root.after(800, anima_led_rosu)         # programam un nou apel al functiei peste 800 ms (pentru palpaire)
    else:
        canvas.itemconfig(led_red, fill="grey") # daca nu mai suntem in pericol, stingem LED-ul rosu


# beep repetat in zona rosie (pericol)
red_beep_after_id = None   # variabila in care pastram ID-ul timerului creat de root.after


def porneste_bip_rosu():
    """
    Porneste bip-uri repetate cand suntem in zona rosie (pericol).
    """
    global red_beep_after_id
    bip_o_data(2000, 90)                      # facem un bip scurt, ascutit (frecventa 2000 Hz)
    red_beep_after_id = root.after(500, porneste_bip_rosu)  # programam urmatorul bip peste 500 ms


def opreste_bip_rosu():
    """
    Opreste bip-urile repetate din zona rosie.
    """
    global red_beep_after_id
    if red_beep_after_id is not None:         # daca avem un timer activ...
        try:
            root.after_cancel(red_beep_after_id)  # anulam timerul (oprim apelurile repetate)
        except:
            pass
        red_beep_after_id = None             # resetam ID-ul ca sa stim ca nu mai este activ


# variabila care retine zona anterioara (safe / warn / danger)
last_zone = None
suppress_log = False        #nu dubleaza log-ul

def actualizeaza_starea(event=None):
    """
    Actualizeaza LED-urile, textele si bip-urile in functie de distanta fata de obstacol.
    """
    global last_zone
    d = dist_var.get()                        # citim distanta curenta
    lbl_value.config(text=f"{d:.0f} cm")      # afisam distanta rotunjita la 0 zecimale

    # determinam in ce zona ne aflam pe baza distantei
    if d > 60:
        zone = "safe"  # zona sigura
        stare_text = "Sigura"  # text asociat zonei

    elif 30 < d <= 60:
        zone = "warn"  # zona de atentie
        stare_text = "Atentie"  # text asociat zonei
    else:
        zone = "danger"  # zona pericol
        stare_text = "Pericol"  # text asociat zonei

    # Actualizam LED-urile si textul in functie de zona
    if zone == "safe":
        opreste_bip_rosu()                    # oprim bipurile repetate
        reseteaza_leduri()                    # stingem toate LED-urile
        canvas.itemconfig(led_green, fill="limegreen")  # aprindem LED-ul verde
        lbl_status.config(text="Stare: Sigura", fg="green")  # text stare si culoare verde

    elif zone == "warn":
        opreste_bip_rosu()                    # daca venim din rosu, oprim bipurile
        reseteaza_leduri()                    # stingem toate LED-urile
        canvas.itemconfig(led_yellow, fill="yellow")   # aprindem LED-ul galben
        lbl_status.config(text="Stare: Atentie", fg="orange")  # text stare si culoare portocalie

    else:  # danger
        # in zona de pericol stingem verdele si galbenul (ca siguranta)
        canvas.itemconfig(led_green, fill="grey")
        canvas.itemconfig(led_yellow, fill="grey")

        lbl_status.config(text="Stare: Pericol!", fg="red")   # afisam mesaj de pericol
        anima_led_rosu()                                      # pornim animatia LED-ului rosu (palpaire)

        # pornim bipurile repetate doar cand intram NOU in zona danger (tranzitie)
        if last_zone != "danger":
            porneste_bip_rosu()

    # Bip doar la tranzitia in zona galbena (warn)
    if zone != last_zone:  # daca s-a schimbat zona fata de ultima stare
        if zone == "warn":
            bip_o_data(1200, 70)  # un bip de tranzitie cand intram in galben

    global suppress_log

    if not suppress_log:
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        log_entries.append((timestamp, f"{d:.0f}", stare_text))

        if 'lst_log' in globals():
            lst_log.insert(END, f"{timestamp} | {d:.0f} cm | {stare_text}")

    last_zone = zone  # actualizam zona curenta ca zona "anterioara" pentru urmatorul apel

def adauga_citire_manuala():
    """
    Introducere manuala: citim distanta din Entry, validam, actualizam UI (LED-uri),
    apoi adaugam o inregistrare in istoric.
    """
    global suppress_log

    val = entry_dist.get().strip()
    if not val:
        messagebox.showwarning("Introducere date", "Introduceți o distanță (0 - 100 cm).")
        return

    try:
        d = float(val)
    except ValueError:
        messagebox.showwarning("Introducere date", "Distanța trebuie să fie un număr.")
        return

    if d < 0 or d > 100:
        messagebox.showwarning("Introducere date", "Distanța trebuie să fie între 0 și 100 cm.")
        return

    # calculam starea ca in restul aplicatiei
    if d > 60:
        stare_text = "Sigura"
    elif 30 < d <= 60:
        stare_text = "Atentie"
    else:
        stare_text = "Pericol"

    # actualizam slider + leduri fara sa logam automat
    suppress_log = True
    dist_var.set(d)
    actualizeaza_starea()
    suppress_log = False

    # adaugam manual in istoric
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    log_entries.append((timestamp, f"{d:.0f}", stare_text))
    lst_log.insert(END, f"{timestamp} | {d:.0f} cm | {stare_text}")

    # optional: golim entry
    entry_dist.delete(0, END)

def cauta_in_istoric():
    """
    Cautare fara surprize:

    - Daca scrii:
        * "8cm" / "8 cm" / "dist:8"  -> cauta distanta EXACTA = 8
    - Altfel:
        * orice text sau numar (01, 03, 22, 2026, 12:30, ian) -> cauta in TIMP + STARE
    """
    q_raw = entry_search.get().strip()
    q = q_raw.lower()

    if not q:
        messagebox.showwarning("Căutare", "Introdu ceva pentru căutare.")
        return
    # daca utilizatorul introduce o singura cifra (ex: "3"),
    # evitam cautarea ambigua (3 apare in 03, 30, 13, 2026 etc.)
    if q.isdigit() and len(q) == 1:
        messagebox.showinfo(
            "Căutare",
            "Pentru cifre simple, folosește format complet.\n"
            "Exemple:\n"
            " - 03 (zi)\n"
            " - 30 (minute)\n"
            " - 11:03 (ora)\n"
            " - 8cm (distanta)"
        )
        return

    lst_log.selection_clear(0, END)
    gasit = False
    first_index = None

    # --- Detectam explicit cautare de distanta ---
    cauta_distanta = False
    dist_cautata = None

    # acceptam: "8cm", "8 cm"
    q_nospace = q.replace(" ", "")
    if q_nospace.endswith("cm") and q_nospace[:-2].isdigit():
        cauta_distanta = True
        dist_cautata = q_nospace[:-2]  # "8"

    # acceptam: "dist:8"
    elif q.startswith("dist:") and q[5:].strip().isdigit():
        cauta_distanta = True
        dist_cautata = q[5:].strip()

    # altfel: cautare generala in timp + stare
    for i in range(lst_log.size()):
        line = lst_log.get(i)

        parts = line.split("|")
        if len(parts) != 3:
            continue

        timp = parts[0].strip().lower()
        dist = parts[1].strip().lower()          # ex: "100 cm"
        dist_num = dist.replace("cm", "").strip() # ex: "100"
        stare = parts[2].strip().lower()

        match = False

        if cauta_distanta:
            # potrivire exacta pe distanta
            if dist_num == dist_cautata:
                match = True
        else:
            # cautare in timp + stare (si optional in linia intreaga)
            if q in timp or q in stare:
                match = True

        if match:
            lst_log.selection_set(i)
            gasit = True
            if first_index is None:
                first_index = i

    if gasit and first_index is not None:
        lst_log.see(first_index)
    else:
        messagebox.showinfo("Căutare", "Nu am găsit rezultate.")

def reseteaza():
    """
    Reseteaza simularorul la starea initiala (distanta 100 cm, fara bipuri, LED-uri actualizate).
    """
    global demo_running, demo_after_id

    dist_var.set(100)             # setam distanta inapoi la 100 cm
    opreste_bip_rosu()            # oprim orice bip-uri repetate din zona rosie

    # oprim si demo-ul daca ruleaza
    if demo_running:
        demo_running = False
        if demo_after_id is not None:
            try:
                root.after_cancel(demo_after_id)
            except:
                pass
            demo_after_id = None
        btn_demo.config(text="▶️ Porneste demo")

    actualizeaza_starea()         # actualizam LED-urile si textele in functie de noua distanta


def arata_about():
    messagebox.showinfo(
        "About",
        "Simulator de asistenta la parcare"
    )


def salveaza_txt():
    """
    Salveaza istoricul simularii intr-un fisier TXT. (ADAUGAT)
    """
    if not log_entries:  # daca nu exista date inregistrate
        messagebox.showwarning("Salvare", "Nu exista date de salvat.")
        return

    # deschidem o fereastra pentru a alege locul si numele fisierului
    file_path = filedialog.asksaveasfilename(
        title="Salveaza ca...",
        defaultextension=".txt",
        filetypes=[("Fisier text", "*.txt")]
    )

    if not file_path:  # daca utilizatorul apasa Cancel
        return

    # scriem in fisier toate inregistrarile din log_entries
    with open(file_path, "w", encoding="utf-8") as f:
        f.write("Timp\tDistanta(cm)\tStare\n")  # antet
        for ts, dist, stare in log_entries:
            f.write(f"{ts}\t{dist}\t{stare}\n")

    messagebox.showinfo("Salvare", "Datele au fost salvate cu succes in fisierul TXT.")


def salveaza_xlsx():
    """
    Salveaza istoricul simularii intr-un fisier Excel (.xlsx). (ADAUGAT)
    """
    if not log_entries:  # daca nu exista date
        messagebox.showwarning("Salvare", "Nu exista date de salvat.")
        return

    if not HAS_OPENPYXL:  # daca openpyxl nu e instalat
        messagebox.showerror(
            "Eroare",
            "Modulul 'openpyxl' nu este instalat.\nInstaleaza-l cu:\n  pip install openpyxl"
        )
        return

    # alegem locatia si numele fisierului Excel
    file_path = filedialog.asksaveasfilename(
        title="Salveaza ca...",
        defaultextension=".xlsx",
        filetypes=[("Fisier Excel", "*.xlsx")]
    )

    if not file_path:  # daca utilizatorul apasa Cancel
        return

    # cream un nou fisier Excel
    wb = Workbook()
    ws = wb.active
    ws.title = "Date senzor"

    # scriem antetele
    ws.append(["Timp", "Distanta(cm)", "Stare"])

    # scriem fiecare intrare din log_entries ca un rand in Excel
    for ts, dist, stare in log_entries:
        ws.append([ts, dist, stare])

    wb.save(file_path)  # salvam fisierul pe disc

    messagebox.showinfo("Salvare", "Datele au fost salvate cu succes in fisierul XLSX.")


# functii editare / stergere lista
def sterge_selectia():
    """
    Sterge inregistrarea selectata din lista si din log_entries.
    """
    if not log_entries:
        messagebox.showwarning("Stergere", "Nu exista inregistrari in istoric.")
        return

    sel = lst_log.curselection()
    if not sel:
        messagebox.showwarning("Stergere", "Nu este selectata nicio inregistrare.")
        return

    index = sel[0]               # indexul elementului selectat
    del log_entries[index]       # stergem din lista interna
    lst_log.delete(index)        # stergem din lista afisata


def sterge_tot():
    """
    Sterge toate inregistrarile din lista si din log_entries.
    """
    if not log_entries:
        messagebox.showwarning("Stergere", "Nu exista inregistrari de sters.")
        return

    if not messagebox.askyesno("Stergere tot", "Esti sigur ca vrei sa stergi intreg istoricul?"):
        return

    log_entries.clear()          # golim lista interna
    lst_log.delete(0, END)       # stergem toate liniile din Listbox


def editeaza_selectia():
    """
    Permite editarea unei înregistrări selectate din lista istoric.
    """
    if not log_entries:
        messagebox.showwarning("Editare", "Nu exista înregistrari în istoric.")
        return

    sel = lst_log.curselection()
    if not sel:
        messagebox.showwarning("Editare", "Selectează o inregistrare pentru a o edita.")
        return

    index = sel[0]
    ts, dist, stare = log_entries[index]

    new_dist = simpledialog.askinteger(
        "Editare distanță",
        "Introduceți noua distanță (0 - 100 cm):",
        minvalue=0,
        maxvalue=100
    )

    if new_dist is None:
        return  # utilizatorul a apasat Cancel

    if new_dist > 60:
        new_stare = "Sigura"
    elif 30 < new_dist <= 60:
        new_stare = "Atentie"
    else:
        new_stare = "Pericol"

    log_entries[index] = (ts, str(new_dist), new_stare)

    lst_log.delete(index)
    lst_log.insert(index, f"{ts} | {new_dist} cm | {new_stare}")

    messagebox.showinfo("Succes", "Inregistrarea a fost actualizata.")


# control sunet
def toggle_sound():
    global sound_enabled
    sound_enabled = not sound_enabled


def toggle_theme():
    """
    Schimba intre Light si Dark Mode pe baza valorii theme_var.
    """
    dark_on = theme_var.get()  # citim starea switch-ului: True = Dark, False = Light

    if dark_on:
        # ---- DARK MODE ----
        bg_main = "#1e1e1e"        # fundal principal
        fg_main = "#ffffff"        # text principal
        canvas_bg = "#2b2b2b"      # fundal pentru canvas
        trough = "#555555"         # culoare canal slider
        btn_bg = "#333333"         # fundal butoane
    else:
        # ---- LIGHT MODE ----
        bg_main = "#f4f4f4"
        fg_main = "#000000"
        canvas_bg = "white"
        trough = "#ddd"
        btn_bg = "#0078D7"

    # fundal fereastra
    root.configure(bg=bg_main)
    # FRAME-URI (altfel raman fasii albe)
    options_frame.config(bg=bg_main)
    manual_frame.config(bg=bg_main)
    search_frame.config(bg=bg_main)

    # Label-urile din frame-uri (la tine nu sunt in variabile, deci le gasim cu winfo_children)
    for w in manual_frame.winfo_children():
        if isinstance(w, Label):
            w.config(bg=bg_main, fg=fg_main)
    for w in search_frame.winfo_children():
        if isinstance(w, Label):
            w.config(bg=bg_main, fg=fg_main)

    # Entry-urile (altfel raman albe)
    entry_bg = "#2b2b2b" if dark_on else "white"
    entry_fg = "#ffffff" if dark_on else "#000000"
    entry_dist.config(bg=entry_bg, fg=entry_fg, insertbackground=entry_fg)
    entry_search.config(bg=entry_bg, fg=entry_fg, insertbackground=entry_fg)

    # labeluri
    lbl_title.config(bg=bg_main, fg=fg_main)
    lbl_status.config(bg=bg_main)            # culoarea textului ei se schimba in actualizeaza_starea
    lbl_value.config(bg=bg_main, fg=fg_main)

    # slider
    scale.config(bg=bg_main, fg=fg_main, troughcolor=trough)

    # canvas (led-uri)
    canvas.config(bg=canvas_bg, highlightbackground="#999999")

    # checkbutton sunet
    chk_sound.config(bg=bg_main, fg=fg_main, selectcolor=bg_main, activebackground=bg_main)

    if dark_on:
        # in dark mode: butoane uniforme
        style_button(btn_demo, "#333333")
        style_button(btn_reset, "#333333")
        style_button(btn_about, "#333333")
        style_button(btn_save_txt, "#333333")
        style_button(btn_save_xlsx, "#333333")
        style_button(btn_edit, "#333333")
        style_button(btn_del_sel, "#333333")
        style_button(btn_del_all, "#333333")
    else:
        # inapoi pe light: culorile tale originale
        style_button(btn_demo, "#007ACC")
        style_button(btn_reset, "#28A745")
        style_button(btn_about, "#6c757d")
        style_button(btn_save_txt, "#ff8800")
        style_button(btn_save_xlsx, "#9b59b6")
        style_button(btn_edit, "#6c5ce7")
        style_button(btn_del_sel, "#e74c3c")
        style_button(btn_del_all, "#95a5a6")

    # si butonul switch pentru tema
    switch_theme.config(bg=bg_main, fg=fg_main, selectcolor=bg_main, activebackground=bg_main)


# control sunet + dark mode (centrate, dar cu distanta între ele)
options_frame = Frame(root, bg="#f4f4f4")
options_frame.grid(row=8, column=0, columnspan=3, pady=(0, 8), sticky="ew")
options_frame.grid_columnconfigure(0, minsize=200)
options_frame.grid_columnconfigure(1, minsize=200)
options_frame.grid_propagate(False)   # nu lasa frame-ul sa se redimensioneze dupa continut
options_frame.config(width=420, height=30)  # dimensiune fixa (ajustezi width daca vrei)

chk_sound = Checkbutton(options_frame,
                        text="Sunet activ",
                        bg="#f4f4f4",
                        font=("Segoe UI", 10),
                        command=toggle_sound)
chk_sound.select()
chk_sound.grid(row=0, column=0, padx=20)   # distanta intre butoane

theme_var = BooleanVar(master=root, value=False)  # variabila pentru dark mode

switch_theme = Checkbutton(options_frame,
                           text="🌙 Dark mode",
                           variable=theme_var,
                           onvalue=True,
                           offvalue=False,
                           command=toggle_theme,
                           bg="#f4f4f4",
                           font=("Segoe UI", 10),
                           relief="flat",
                           selectcolor="#f4f4f4",activebackground="#f4f4f4")
switch_theme.grid(row=0, column=1, padx=20)
chk_sound.config(width=14, anchor="w")      #opreste saritul la prima comutare
switch_theme.config(width=14, anchor="w")


# demo automat
demo_running = False
demo_after_id = None


def pas_demo():
    """
    Un pas al simularii: micsoreaza distanta ca si cum masina se apropie de obstacol.
    """
    global demo_after_id, demo_running

    if not demo_running:
        return

    d = dist_var.get()
    d -= 2  # scadem 2 cm la fiecare pas

    if d < 0:
        # am "lovit" obstacolul -> reluam de la 100 cm
        d = 100

    dist_var.set(d)
    actualizeaza_starea()
    demo_after_id = root.after(150, pas_demo)  # repetam la 150 ms


def toggle_demo():
    """
    Porneste sau opreste modul demo.
    """
    global demo_running, demo_after_id

    # vrem sa PORNIM demo-ul
    if not demo_running:

        # ❗ NU permitem demo cu distanta 0 cm
        if dist_var.get() <= 0:
            messagebox.showwarning(
                "Demo",
                "Nu poti porni demo-ul cu distanta 0 cm.\n"
                "Muta sliderul putin spre dreapta si incearca din nou."
            )
            return

        demo_running = True
        btn_demo.config(text="⏹️ Opreste demo")
        pas_demo()

    # vrem sa OPRIM demo-ul
    else:
        demo_running = False
        btn_demo.config(text="▶️ Porneste demo")
        if demo_after_id is not None:
            try:
                root.after_cancel(demo_after_id)
            except:
                pass
            demo_after_id = None



# BUTOANE (Demo / Reset / About)
btn_demo = Button(root, text="▶️ Porneste demo", command=toggle_demo)
style_button(btn_demo, "#007ACC")    # albastru modern
btn_demo.grid(column=0, row=9, pady=6, padx=10, sticky="ew")

btn_reset = Button(root, text="🔄 Reset", command=reseteaza)
style_button(btn_reset, "#28A745")   # verde modern
btn_reset.grid(column=1, row=9, pady=6, padx=10, sticky="ew")

btn_about = Button(root, text="ℹ️ About", command=arata_about)
style_button(btn_about, "#6c757d")   # gri elegant
btn_about.grid(column=2, row=9, pady=6, padx=10, sticky="ew")


# BUTOANE SALVARE (TXT / XLSX)
btn_save_txt = Button(root, text="💾 Salveaza TXT", command=salveaza_txt)
style_button(btn_save_txt, "#ff8800")   # portocaliu modern
btn_save_txt.grid(column=0, row=10, pady=6, padx=10, sticky="ew")

btn_save_xlsx = Button(root, text="📊 Salveaza XLSX", command=salveaza_xlsx)
style_button(btn_save_xlsx, "#9b59b6")  # mov modern
btn_save_xlsx.grid(column=1, row=10, pady=6, padx=10, sticky="ew")

# Buton EDITARE
btn_edit = Button(root, text="✏️ Editează", command=editeaza_selectia)
style_button(btn_edit, "#6c5ce7")
btn_edit.grid(row=12, column=0, pady=6, padx=10, sticky="ew")

# Buton STERGE SELECTIA
btn_del_sel = Button(root, text="🗑 Șterge selecția", command=sterge_selectia)
style_button(btn_del_sel, "#e74c3c")
btn_del_sel.grid(row=12, column=1, pady=6, padx=10, sticky="ew")        #padx/pady=spatiere
# Buton STERGE TOT
btn_del_all = Button(root, text="🧹 Șterge tot", command=sterge_tot)
style_button(btn_del_all, "#95a5a6")
btn_del_all.grid(row=12, column=2, pady=6, padx=10, sticky="ew")    #sticky="ew" butonul se intinde pe toata coloana

# LISTA ISTORIC MASURARI
lst_log = Listbox(root, width=60, height=6)
lst_log.grid(row=11, column=0, columnspan=3, padx=10, pady=(10, 4))


# Legare slider -> functie de actualizare
scale.config(command=actualizeaza_starea)   # cand mutam sliderul, se apeleaza actualizeaza_starea
actualizeaza_starea()                       # apelam o data la inceput ca sa seteze starea initiala

# bucla principala Tkinter
root.mainloop()                       # bucla principala a aplicatiei - nu iese pana nu inchizi fereastra
