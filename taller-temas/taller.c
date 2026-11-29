#include <adwaita.h>
#include <string.h>

typedef struct {
    const char *key, *title, *icon, *description, *preview;
    const char *fields[10];
    const char *files[5];
} Section;

static const Section sections[] = {
    {"general", "Escritorio", "preferences-desktop-wallpaper-symbolic", "Elige el fondo de Hyprpaper y los colores que comparten tus aplicaciones.", "escritorio",
     {"Fondo", "Superficie", "Acento", "Marco", "Texto"}, {"hyprpaper.conf", "colors.conf"}},
    {"waybar", "Waybar", "view-list-symbolic", "Ajusta la barra y ordena los módulos de cada zona. Separa los módulos con comas.", "escritorio",
     {"Posición", "Altura", "Separación", "Módulos a la izquierda", "Módulos al centro", "Módulos a la derecha", "Fondo", "Acento", "Texto"},
     {"waybar/config.jsonc", "waybar/style.css"}},
    {"kitty", "Kitty", "utilities-terminal-symbolic", "Personaliza la fuente, la transparencia y los colores de la terminal.", "kitty",
     {"Fuente", "Tamaño", "Opacidad", "Forma del cursor", "Shell", "Fondo", "Texto", "Color del cursor"}, {"kitty/kitty.conf"}},
    {"qt5", "Qt 5", "preferences-desktop-theme-symbolic", "Configura Qt 5 de forma independiente. Las fuentes usan el formato de Qt.", "qt",
     {"Estilo", "Tema de iconos", "Fuente general", "Fuente monoespaciada"}, {"qt5ct/qt5ct.conf", "@qt5"}},
    {"qt6", "Qt 6", "preferences-desktop-theme-symbolic", "Configura Qt 6 de forma independiente. Las fuentes usan el formato de Qt.", "qt",
     {"Estilo", "Tema de iconos", "Fuente general", "Fuente monoespaciada"}, {"qt6ct/qt6ct.conf", "@qt6"}},
    {"gtk", "GTK", "application-x-executable-symbolic", "Ajusta los colores y la letra de las ventanas GTK. Los archivos CSS permiten personalizar más detalles.", "archivos",
     {"Fondo de ventana", "Texto de ventana", "Acento", "Familia tipográfica"}, {"@gtk3", "@gtk4"}},
    {"rofi", "Rofi", "system-search-symbolic", "Configura la tipografía y los iconos del lanzador.", "aplicaciones",
     {"Fuente y tamaño", "Tema de iconos"}, {"rofi/config.rasi", "rofi/launcher.rasi"}},
    {"swaync", "SwayNC", "notification-symbolic", "Ajusta los colores y el tamaño del texto de las notificaciones.", "notificaciones",
     {"Fondo del panel", "Acento", "Tamaño (ej. 13px)"}, {"swaync/config.json", "swaync/style.css"}},
    {"wlogout", "Wlogout", "system-shutdown-symbolic", "Personaliza el menú de apagado.", "apagado",
     {"Familia CSS (ej. monospace)", "Tamaño (ej. 16px)"}, {"wlogout/style.css", "wlogout/layout"}},
    {"btop", "btop", "utilities-system-monitor-symbolic", "Elige los colores del monitor del sistema.", "btop",
     {"Fondo", "Texto", "Acento"}, {"btop/EVA-Dotfiles.theme"}},
    {"fastfetch", "Fastfetch", "computer-symbolic", "Elige el recurso que Fastfetch presenta al abrir la terminal.", "kitty",
     {"Ruta del logo"}, {"fastfetch/config.jsonc"}},
    {"sddm", "Inicio de sesión", "system-lock-screen-symbolic", "Personaliza el fondo, la foto de perfil, el reloj y la paleta de SDDM.", "sddm",
     {"Fuente", "Tamaño", "Color automático", "Reloj de 24 horas", "Color principal", "Acento", "Fondo", "Texto"},
     {"sddm-theme.conf"}},
};

static GtkWindow *window;
static AdwToastOverlay *overlay;
static GtkWidget *body, *sidebar, *apply_button, *editor;
static GtkWidget *entries[10];
static guint field_count;
static gboolean fields_ready;
static char *theme, *repo, *themes, *backend;
static int current = -1;
static gboolean wizard, busy, dirty;

static gboolean original_theme(void)
{
    return g_strcmp0(theme, "Eva01") == 0 || g_strcmp0(theme, "Eva02") == 0;
}

static GtkWidget *box(GtkOrientation orientation, int spacing)
{
    return gtk_box_new(orientation, spacing);
}

static GtkWidget *label(const char *text, const char *style)
{
    GtkWidget *widget = gtk_label_new(text);
    gtk_label_set_xalign(GTK_LABEL(widget), 0);
    gtk_label_set_wrap(GTK_LABEL(widget), TRUE);
    if (style)
        gtk_widget_add_css_class(widget, style);
    return widget;
}

static void toast(const char *text)
{
    adw_toast_overlay_add_toast(overlay, adw_toast_new(text));
}

static void error_dialog(const char *message)
{
    AdwAlertDialog *dialog = ADW_ALERT_DIALOG(adw_alert_dialog_new("No se pudo completar", message));
    adw_alert_dialog_add_response(dialog, "ok", "Cerrar");
    adw_dialog_present(ADW_DIALOG(dialog), GTK_WIDGET(window));
}

static char *run(const char **args, gboolean notify)
{
    GError *error = NULL;
    char *out = NULL, *err = NULL;
    GSubprocess *process = g_subprocess_newv(args, G_SUBPROCESS_FLAGS_STDOUT_PIPE |
                                                  G_SUBPROCESS_FLAGS_STDERR_PIPE, &error);
    gboolean ok = process && g_subprocess_communicate_utf8(process, NULL, NULL, &out, &err, &error)
                          && g_subprocess_get_successful(process);
    if (!ok) {
        if (notify)
            error_dialog(error ? error->message : (err && *err ? err : "El proceso terminó con un error."));
        g_clear_pointer(&out, g_free);
    }
    g_clear_object(&process);
    g_clear_error(&error);
    g_free(err);
    return out;
}

static char *call(const char *command, const char *name, const char *option, const char *value, gboolean notify)
{
    const char *args[] = {"/usr/bin/python3", backend, command, name, option, value, NULL};
    return run(args, notify);
}

static GtkWidget *button(const char *title, const char *style, GCallback callback, gpointer data)
{
    GtkWidget *widget = gtk_button_new_with_label(title);
    if (style)
        gtk_widget_add_css_class(widget, style);
    g_signal_connect(widget, "clicked", callback, data);
    return widget;
}

static gboolean exists(const char *path)
{
    return path && g_file_test(path, G_FILE_TEST_IS_REGULAR);
}

static char *active_theme(void)
{
    g_autofree char *path = g_build_filename(g_get_home_dir(), ".config", "hypr", "colors.conf", NULL);
    g_autofree char *target = g_file_read_link(path, NULL);
    if (!target)
        return g_strdup("");
    g_autofree char *parent = g_path_get_dirname(target);
    return g_path_get_basename(parent);
}

static char *wallpaper_path(const char *name, gboolean login)
{
    if (login) {
        char *path = g_build_filename(themes, name, "sddm-background.jpg", NULL);
        if (exists(path))
            return path;
        g_free(path);
        return g_build_filename(themes, name, "background.jpg", NULL);
    }
    g_autofree char *config = g_build_filename(themes, name, "hyprpaper.conf", NULL);
    g_autofree char *text = NULL;
    if (g_file_get_contents(config, &text, NULL, NULL)) {
        g_autoptr(GRegex) pattern = g_regex_new("(?m)^[ \\t]*path[ \\t]*=[ \\t]*([^\\r\\n]+)", 0, 0, NULL);
        g_autoptr(GMatchInfo) match = NULL;
        if (g_regex_match(pattern, text, 0, &match)) {
            g_autofree char *value = g_match_info_fetch(match, 1);
            g_strstrip(value);
            if (g_str_has_prefix(value, "~/"))
                return g_build_filename(g_get_home_dir(), value + 2, NULL);
            if (g_path_is_absolute(value))
                return g_strdup(value);
            return g_build_filename(themes, name, value, NULL);
        }
    }
    return g_build_filename(themes, name, "background.jpg", NULL);
}

static GtkWidget *picture(const char *path, int height)
{
    GtkWidget *widget = gtk_picture_new();
    gtk_picture_set_content_fit(GTK_PICTURE(widget), GTK_CONTENT_FIT_COVER);
    gtk_widget_set_size_request(widget, -1, height);
    gtk_widget_set_hexpand(widget, TRUE);
    gtk_widget_add_css_class(widget, "preview");
    gtk_widget_set_overflow(widget, GTK_OVERFLOW_HIDDEN);
    if (exists(path)) {
        int width = height >= 100 ? height * 16 / 9 : 145;
        g_autoptr(GdkPixbuf) pixbuf = gdk_pixbuf_new_from_file_at_scale(path, width, height, TRUE, NULL);
        if (pixbuf) {
            g_autoptr(GdkTexture) texture = gdk_texture_new_for_pixbuf(pixbuf);
            gtk_picture_set_paintable(GTK_PICTURE(widget), GDK_PAINTABLE(texture));
        } else {
            gtk_picture_set_filename(GTK_PICTURE(widget), path);
        }
    }
    return widget;
}

static void render(void);
static gboolean save_fields(void);
static const char *choice_value(GtkWidget *widget);
static void show_create(GtkButton *, gpointer);

static void mark_dirty(GtkEditable *field, gpointer data)
{
    dirty = TRUE;
}

static void change_page(GtkButton *widget, gpointer data)
{
    if (dirty && !save_fields())
        return;
    current = GPOINTER_TO_INT(data);
    if (current < 0)
        wizard = FALSE;
    render();
}

static void select_theme(GtkButton *widget, gpointer name)
{
    g_free(theme);
    theme = g_strdup(name);
    current = 0;
    render();
}

static void set_repo_done(GObject *object, GAsyncResult *result, gpointer data)
{
    g_autoptr(GFile) file = gtk_file_dialog_select_folder_finish(GTK_FILE_DIALOG(object), result, NULL);
    if (!file)
        return;
    g_autofree char *path = g_file_get_path(file);
    g_autofree char *answer = call("set-repo", path, NULL, NULL, TRUE);
    if (!answer)
        return;
    g_free(repo);
    repo = g_strdup(path);
    render();
}

static void choose_repo(GtkButton *widget, gpointer data)
{
    if (dirty && !save_fields())
        return;
    g_autoptr(GtkFileDialog) dialog = gtk_file_dialog_new();
    gtk_file_dialog_set_title(dialog, "Ubicación de los dotfiles");
    gtk_file_dialog_select_folder(dialog, window, NULL, set_repo_done, NULL);
}

static void build_gallery(void)
{
    g_autofree char *active = active_theme();
    GtkWidget *heading = box(GTK_ORIENTATION_HORIZONTAL, 16);
    gtk_box_append(GTK_BOX(body), heading);
    GtkWidget *title = label("Temas", "title-1");
    gtk_widget_set_hexpand(title, TRUE);
    gtk_box_append(GTK_BOX(heading), title);
    gtk_box_append(GTK_BOX(heading), button("Nuevo tema", "suggested-action", G_CALLBACK(show_create), NULL));
    gtk_box_append(GTK_BOX(body), label("Selecciona un tema para editarlo. También puedes empezar con una base neutra.", "dim-label"));
    GtkWidget *grid = gtk_flow_box_new();
    gtk_widget_set_valign(grid, GTK_ALIGN_START);
    gtk_flow_box_set_selection_mode(GTK_FLOW_BOX(grid), GTK_SELECTION_NONE);
    gtk_flow_box_set_max_children_per_line(GTK_FLOW_BOX(grid), 2);
    gtk_flow_box_set_min_children_per_line(GTK_FLOW_BOX(grid), 1);
    gtk_flow_box_set_homogeneous(GTK_FLOW_BOX(grid), TRUE);
    gtk_flow_box_set_row_spacing(GTK_FLOW_BOX(grid), 14);
    gtk_flow_box_set_column_spacing(GTK_FLOW_BOX(grid), 14);
    gtk_box_append(GTK_BOX(body), grid);

    g_autoptr(GDir) dir = g_dir_open(themes, 0, NULL);
    const char *name;
    g_autoptr(GPtrArray) names = g_ptr_array_new_with_free_func(g_free);
    while (dir && (name = g_dir_read_name(dir))) {
        g_autofree char *config = g_build_filename(themes, name, "colors.conf", NULL);
        if (*name != '.' && exists(config))
            g_ptr_array_add(names, g_strdup(name));
    }
    if (!names->len)
        gtk_box_append(GTK_BOX(body), label("No hay temas instalados en ~/.config/themes.", NULL));

    for (guint i = 0; i < names->len; i++) {
        name = g_ptr_array_index(names, i);
        g_autofree char *path = wallpaper_path(name, FALSE);
        GtkWidget *card = gtk_button_new();
        gtk_widget_add_css_class(card, "theme-card");
        GtkWidget *content = box(GTK_ORIENTATION_VERTICAL, 0);
        gtk_box_append(GTK_BOX(content), picture(path, 135));
        GtkWidget *caption = box(GTK_ORIENTATION_HORIZONTAL, 12);
        gtk_widget_add_css_class(caption, "caption");
        GtkWidget *caption_title = label(name, "title-3");
        gtk_widget_set_hexpand(caption_title, TRUE);
        gtk_box_append(GTK_BOX(caption), caption_title);
        gtk_box_append(GTK_BOX(caption), gtk_image_new_from_icon_name("document-edit-symbolic"));
        if (g_str_equal(active, name))
            gtk_box_append(GTK_BOX(caption), label("En uso", "active-tag"));
        gtk_box_append(GTK_BOX(content), caption);
        gtk_button_set_child(GTK_BUTTON(card), content);
        g_object_set_data_full(G_OBJECT(card), "theme-name", g_strdup(name), g_free);
        g_signal_connect(card, "clicked", G_CALLBACK(select_theme), g_object_get_data(G_OBJECT(card), "theme-name"));
        gtk_flow_box_append(GTK_FLOW_BOX(grid), card);
    }
}

static void apply_finished(GObject *object, GAsyncResult *result, gpointer data)
{
    GError *error = NULL;
    g_autofree char *err = NULL;
    gboolean ok = g_subprocess_communicate_utf8_finish(G_SUBPROCESS(object), result, NULL, &err, &error);
    busy = FALSE;
    gtk_widget_set_sensitive(editor, TRUE);
    gtk_widget_set_sensitive(sidebar, TRUE);
    gtk_button_set_label(GTK_BUTTON(apply_button), "Aplicar tema");
    if (ok && g_subprocess_get_successful(G_SUBPROCESS(object)))
        toast("Tema aplicado");
    else
        error_dialog(error ? error->message : (err && *err ? err : "Falló el cambio de tema."));
    g_clear_error(&error);
}

static void apply(GtkButton *widget, gpointer data)
{
    if (!theme || busy || (dirty && !save_fields()))
        return;
    GError *error = NULL;
    g_autoptr(GSubprocess) process = g_subprocess_new(G_SUBPROCESS_FLAGS_STDOUT_SILENCE | G_SUBPROCESS_FLAGS_STDERR_PIPE,
               &error, "/usr/bin/python3", backend, "apply", theme, NULL);
    if (!process) {
        error_dialog(error->message);
        g_error_free(error);
        return;
    }
    busy = TRUE;
    gtk_widget_set_sensitive(editor, FALSE);
    gtk_widget_set_sensitive(sidebar, FALSE);
    gtk_button_set_label(GTK_BUTTON(apply_button), "Aplicando…");
    g_subprocess_communicate_utf8_async(process, NULL, NULL, apply_finished, NULL);
}

static gboolean save_fields(void)
{
    const Section *s = &sections[current];
    const char *args[16] = {"/usr/bin/python3", backend, "save", theme, s->key};
    g_autoptr(GPtrArray) numbers = g_ptr_array_new_with_free_func(g_free);
    if (!fields_ready)
        return FALSE;
    for (guint i = 0; i < field_count; i++) {
        GtkWidget *field = entries[i];
        if (GTK_IS_DROP_DOWN(field))
            args[5 + i] = choice_value(field);
        else if (GTK_IS_SWITCH(field))
            args[5 + i] = gtk_switch_get_active(GTK_SWITCH(field)) ? "true" : "false";
        else if (GTK_IS_SPIN_BUTTON(field)) {
            char number[G_ASCII_DTOSTR_BUF_SIZE];
            gtk_spin_button_update(GTK_SPIN_BUTTON(field));
            g_ascii_formatd(number, sizeof number, gtk_spin_button_get_digits(GTK_SPIN_BUTTON(field)) ? "%.2f" : "%.0f",
                            gtk_spin_button_get_value(GTK_SPIN_BUTTON(field)));
            g_ptr_array_add(numbers, g_strdup(number));
            args[5 + i] = g_ptr_array_index(numbers, numbers->len - 1);
        } else {
            args[5 + i] = gtk_editable_get_text(GTK_EDITABLE(field));
        }
    }
    g_autofree char *answer = run(args, TRUE);
    if (!answer)
        return FALSE;
    dirty = FALSE;
    return TRUE;
}

static void save_clicked(GtkButton *widget, gpointer data)
{
    if (save_fields())
        toast("Ajustes guardados");
}

static void image_done(GObject *object, GAsyncResult *result, gpointer data)
{
    g_autoptr(GFile) file = gtk_file_dialog_open_finish(GTK_FILE_DIALOG(object), result, NULL);
    if (!file)
        return;
    g_autofree char *path = g_file_get_path(file);
    if (!path)
        return;
    g_autofree char *answer = call("image", theme, data, path, TRUE);
    if (answer) {
        render();
        toast("Imagen guardada");
    }
}

static void choose_image(GtkButton *widget, gpointer role)
{
    if (dirty && !save_fields())
        return;
    g_autoptr(GtkFileDialog) dialog = gtk_file_dialog_new();
    gtk_file_dialog_set_title(dialog, g_str_equal(role, "avatar") ? "Elegir foto de perfil de SDDM" : "Seleccionar una imagen");
    g_autoptr(GListStore) filters = g_list_store_new(GTK_TYPE_FILE_FILTER);
    g_autoptr(GtkFileFilter) filter = gtk_file_filter_new();
    gtk_file_filter_set_name(filter, "Imágenes");
    gtk_file_filter_add_mime_type(filter, "image/*");
    g_list_store_append(filters, filter);
    gtk_file_dialog_set_filters(dialog, G_LIST_MODEL(filters));
    gtk_file_dialog_open(dialog, window, NULL, image_done, role);
}

static void reset_avatar(GtkButton *widget, gpointer data)
{
    if (dirty && !save_fields())
        return;
    g_autofree char *answer = call("reset-avatar", theme, NULL, NULL, TRUE);
    if (answer) {
        render();
        toast("Se usará la foto original al aplicar");
    }
}

static void add_avatar_row(void)
{
    g_autofree char *custom = g_build_filename(themes, theme, "sddm-avatar.jpg", NULL);
    g_autofree char *original = g_build_filename(repo, "sddm-theme", "eva", "assets", "avatar.jpg", NULL);
    gboolean customized = exists(custom);
    const char *preview_path = customized ? custom : original;

    GtkWidget *row = box(GTK_ORIENTATION_HORIZONTAL, 14);
    GtkWidget *thumbnail = picture(preview_path, 76);
    gtk_widget_set_size_request(thumbnail, 76, 76);
    gtk_widget_set_hexpand(thumbnail, FALSE);
    gtk_box_append(GTK_BOX(row), thumbnail);

    GtkWidget *labels = box(GTK_ORIENTATION_VERTICAL, 3);
    gtk_widget_set_hexpand(labels, TRUE);
    gtk_widget_set_valign(labels, GTK_ALIGN_CENTER);
    gtk_box_append(GTK_BOX(labels), label("Foto de perfil", "heading"));
    gtk_box_append(GTK_BOX(labels), label(customized ? "Personalizada para este tema" : "Foto original de EVA", "dim-label"));
    gtk_box_append(GTK_BOX(row), labels);
    if (customized) {
        GtkWidget *reset = button("Usar original", "flat", G_CALLBACK(reset_avatar), NULL);
        gtk_widget_set_valign(reset, GTK_ALIGN_CENTER);
        gtk_box_append(GTK_BOX(row), reset);
    }
    GtkWidget *choose = button("Elegir foto…", NULL, G_CALLBACK(choose_image), "avatar");
    gtk_widget_set_valign(choose, GTK_ALIGN_CENTER);
    gtk_box_append(GTK_BOX(row), choose);
    gtk_box_append(GTK_BOX(body), row);
}

static void text_save(AdwAlertDialog *dialog, const char *response, gpointer data)
{
    if (!g_str_equal(response, "save"))
        return;
    GtkTextBuffer *buffer = data;
    GtkTextIter first, last;
    gtk_text_buffer_get_bounds(buffer, &first, &last);
    g_autofree char *content = gtk_text_buffer_get_text(buffer, &first, &last, FALSE);
    GError *error = NULL;
    const char *path = g_object_get_data(G_OBJECT(dialog), "path");
    if (!g_file_set_contents_full(path, content, -1, G_FILE_SET_CONTENTS_CONSISTENT, 0644, &error)) {
        error_dialog(error->message);
        g_error_free(error);
    } else {
        render();
        toast("Archivo guardado");
    }
}

static char *file_path(const char *file)
{
    if (g_str_has_prefix(file, "@gtk"))
        return g_strdup_printf("%s/.themes/%s/gtk-%c.0/gtk.css", g_get_home_dir(), theme, file[4]);
    if (g_str_has_prefix(file, "@qt"))
        return g_strdup_printf("%s/%s/qt%cct/colors/%s.conf", themes, theme, file[3], theme);
    if (original_theme() && (g_str_has_prefix(file, "kitty/") || g_str_has_prefix(file, "fastfetch/"))) {
        char *path = g_build_filename(repo, "themes", theme, file, NULL);
        if (exists(path))
            return path;
        g_free(path);
    }
    return g_build_filename(themes, theme, file, NULL);
}

static void edit_file(GtkButton *widget, gpointer data)
{
    if (dirty && !save_fields())
        return;
    g_autofree char *path = file_path(data);
    g_autofree char *text = NULL;
    if (!g_file_get_contents(path, &text, NULL, NULL)) {
        error_dialog("El archivo no existe en este tema.");
        return;
    }
    g_autofree char *basename = g_path_get_basename(path);
    AdwAlertDialog *dialog = ADW_ALERT_DIALOG(adw_alert_dialog_new(basename, "Edita la configuración del componente."));
    adw_dialog_set_content_width(ADW_DIALOG(dialog), 780);
    GtkWidget *scroll = gtk_scrolled_window_new();
    gtk_scrolled_window_set_min_content_height(GTK_SCROLLED_WINDOW(scroll), 365);
    GtkWidget *view = gtk_text_view_new();
    gtk_text_view_set_monospace(GTK_TEXT_VIEW(view), TRUE);
    GtkTextBuffer *buffer = gtk_text_view_get_buffer(GTK_TEXT_VIEW(view));
    gtk_text_buffer_set_text(buffer, text, -1);
    gtk_scrolled_window_set_child(GTK_SCROLLED_WINDOW(scroll), view);
    adw_alert_dialog_set_extra_child(dialog, scroll);
    adw_alert_dialog_add_responses(dialog, "cancel", "Cancelar", "save", "Guardar archivo", NULL);
    adw_alert_dialog_set_close_response(dialog, "cancel");
    adw_alert_dialog_set_response_appearance(dialog, "save", ADW_RESPONSE_SUGGESTED);
    g_object_set_data_full(G_OBJECT(dialog), "path", g_strdup(path), g_free);
    g_signal_connect(dialog, "response", G_CALLBACK(text_save), buffer);
    adw_dialog_present(ADW_DIALOG(dialog), GTK_WIDGET(window));
}

static void color_changed(GtkColorDialogButton *button, GParamSpec *property, gpointer entry)
{
    const GdkRGBA *color = gtk_color_dialog_button_get_rgba(button);
    g_autofree char *hex = g_strdup_printf("#%02x%02x%02x", (int)(color->red * 255 + .5),
                                         (int)(color->green * 255 + .5), (int)(color->blue * 255 + .5));
    gtk_editable_set_text(GTK_EDITABLE(entry), hex);
}

static void value_notify(GObject *field, GParamSpec *property, gpointer data)
{
    dirty = TRUE;
}

static void numeric_changed(GtkSpinButton *field, gpointer data)
{
    dirty = TRUE;
}

static const char *choice_value(GtkWidget *widget)
{
    GtkStringObject *item = gtk_drop_down_get_selected_item(GTK_DROP_DOWN(widget));
    return item ? gtk_string_object_get_string(item) : "";
}

static GtkWidget *setting_row(const Section *s, guint i, const char *value)
{
    const char *title = s->fields[i];
    const char *positions[] = {"top", "bottom", "left", "right", NULL};
    const char *cursors[] = {"block", "beam", "underline", NULL};
    const char **choices = NULL;
    if (g_str_equal(s->key, "waybar") && i == 0)
        choices = positions;
    if (g_str_equal(s->key, "kitty") && i == 3)
        choices = cursors;
    gboolean toggle = g_str_equal(s->key, "sddm") && (i == 2 || i == 3);
    gboolean opacity = g_str_equal(s->key, "kitty") && i == 2;
    gboolean number = opacity || (g_str_equal(s->key, "waybar") && (i == 1 || i == 2))
                     || ((g_str_equal(s->key, "kitty") || g_str_equal(s->key, "sddm")) && i == 1);

    if (choices || toggle || number) {
        AdwActionRow *row = ADW_ACTION_ROW(adw_action_row_new());
        adw_preferences_row_set_title(ADW_PREFERENCES_ROW(row), title);
        GtkWidget *field;
        if (choices) {
            field = gtk_drop_down_new_from_strings(choices);
            for (guint j = 0; choices[j]; j++)
                if (g_str_equal(choices[j], value))
                    gtk_drop_down_set_selected(GTK_DROP_DOWN(field), j);
            g_signal_connect(field, "notify::selected", G_CALLBACK(value_notify), NULL);
        } else if (toggle) {
            field = gtk_switch_new();
            gtk_switch_set_active(GTK_SWITCH(field), g_str_equal(value, "true"));
            g_signal_connect(field, "notify::active", G_CALLBACK(value_notify), NULL);
        } else {
            double minimum = opacity || (g_str_equal(s->key, "waybar") && i == 2) ? 0 : 1;
            field = gtk_spin_button_new_with_range(minimum, opacity ? 1 : 100, opacity ? .05 : 1);
            if (opacity || g_str_equal(s->key, "kitty"))
                gtk_spin_button_set_digits(GTK_SPIN_BUTTON(field), 2);
            gtk_spin_button_set_value(GTK_SPIN_BUTTON(field), g_ascii_strtod(value, NULL));
            g_signal_connect(field, "value-changed", G_CALLBACK(numeric_changed), NULL);
            g_signal_connect(field, "changed", G_CALLBACK(mark_dirty), NULL);
        }
        gtk_widget_set_valign(field, GTK_ALIGN_CENTER);
        adw_action_row_add_suffix(row, field);
        entries[i] = field;
        return GTK_WIDGET(row);
    }
    AdwEntryRow *entry = ADW_ENTRY_ROW(adw_entry_row_new());
    adw_preferences_row_set_title(ADW_PREFERENCES_ROW(entry), title);
    entries[i] = GTK_WIDGET(entry);
    gtk_editable_set_text(GTK_EDITABLE(entry), value);
    GdkRGBA color;
    if (*value == '#' && gdk_rgba_parse(&color, value)) {
        g_autoptr(GtkColorDialog) dialog = gtk_color_dialog_new();
        gtk_color_dialog_set_with_alpha(dialog, FALSE);
        // The button takes ownership of the dialog.
        GtkWidget *picker = gtk_color_dialog_button_new(g_steal_pointer(&dialog));
        gtk_widget_set_valign(picker, GTK_ALIGN_CENTER);
        gtk_color_dialog_button_set_rgba(GTK_COLOR_DIALOG_BUTTON(picker), &color);
        g_signal_connect_object(picker, "notify::rgba", G_CALLBACK(color_changed), entry, 0);
        adw_entry_row_add_suffix(entry, picker);
    }
    g_signal_connect(entry, "changed", G_CALLBACK(mark_dirty), NULL);
    return GTK_WIDGET(entry);
}

static void build_section(void)
{
    const Section *s = &sections[current];
    GtkWidget *heading = box(GTK_ORIENTATION_HORIZONTAL, 16);
    gtk_box_append(GTK_BOX(body), heading);
    GtkWidget *title = label(s->title, "title-1");
    gtk_widget_set_hexpand(title, TRUE);
    gtk_box_append(GTK_BOX(heading), title);
    if (wizard) {
        g_autofree char *step = g_strdup_printf("Paso %d de %zu", current + 1, G_N_ELEMENTS(sections));
        gtk_box_append(GTK_BOX(heading), label(step, "active-tag"));
    }
    gtk_box_append(GTK_BOX(body), label(s->description, "dim-label"));

    if (current == 0 || g_str_equal(s->key, "sddm")) {
        gboolean login = current != 0;
        g_autofree char *background = wallpaper_path(theme, login);
        GtkWidget *row = box(GTK_ORIENTATION_HORIZONTAL, 14);
        GtkWidget *thumbnail = picture(background, 82);
        gtk_widget_set_size_request(thumbnail, 140, 82);
        gtk_widget_set_hexpand(thumbnail, FALSE);
        gtk_box_append(GTK_BOX(row), thumbnail);
        GtkWidget *name = label(login ? "Imagen de inicio de sesión" : "Fondo del escritorio", "heading");
        gtk_widget_set_hexpand(name, TRUE);
        gtk_box_append(GTK_BOX(row), name);
        GtkWidget *pick = button("Cambiar imagen…", NULL, G_CALLBACK(choose_image), login ? "sddm" : "desktop");
        gtk_widget_set_valign(pick, GTK_ALIGN_CENTER);
        gtk_box_append(GTK_BOX(row), pick);
        gtk_box_append(GTK_BOX(body), row);
        if (login)
            add_avatar_row();
    }

    field_count = 0;
    fields_ready = FALSE;
    if (s->fields[0]) {
        g_autofree char *output = call("get", theme, s->key, NULL, FALSE);
        g_auto(GStrv) values = output ? g_strsplit(output, "\n", -1) : NULL;
        if (values) {
            guint length = g_strv_length(values);
            AdwPreferencesGroup *group = ADW_PREFERENCES_GROUP(adw_preferences_group_new());
            adw_preferences_group_set_title(group, "Ajustes");
            for (guint i = 0; s->fields[i]; i++) {
                adw_preferences_group_add(group, setting_row(s, i, i < length ? values[i] : ""));
                field_count++;
            }
            fields_ready = TRUE;
            gtk_box_append(GTK_BOX(body), GTK_WIDGET(group));
            GtkWidget *save = button("Guardar ajustes", "suggested-action", G_CALLBACK(save_clicked), NULL);
            gtk_widget_set_halign(save, GTK_ALIGN_START);
            gtk_box_append(GTK_BOX(body), save);
        } else {
            gtk_box_append(GTK_BOX(body), label("No pude cargar los ajustes. Revisa los archivos de esta sección.", "dim-label"));
        }
    }
    GtkWidget *files = gtk_flow_box_new();
    gtk_flow_box_set_selection_mode(GTK_FLOW_BOX(files), GTK_SELECTION_NONE);
    for (guint i = 0; s->files[i]; i++) {
        g_autofree char *path = file_path(s->files[i]);
        if (exists(path)) {
            g_autofree char *caption = g_strdup_printf("Editar %s", s->files[i][0] == '@'
                ? (g_str_has_prefix(s->files[i], "@gtk") ? (i ? "CSS de GTK 4" : "CSS de GTK 3") : "paleta Qt")
                : strrchr(path, '/') + 1);
            gtk_flow_box_append(GTK_FLOW_BOX(files), button(caption, NULL, G_CALLBACK(edit_file), (gpointer)s->files[i]));
        }
    }
    gtk_box_append(GTK_BOX(body), files);
    g_autofree char *base = call("base", theme, NULL, NULL, FALSE);
    if (base)
        g_strchomp(base);
    const char *variant = g_str_equal(base ? base : "", "Eva01") ? "eva01" :
                          g_str_equal(base ? base : "", "Eva02") ? "eva02" : NULL;
    if (variant) {
        g_autofree char *filename = g_strdup_printf("%s-%s.webp", s->preview, variant);
        g_autofree char *preview = g_build_filename(repo, "docs", "media", filename, NULL);
        if (exists(preview)) {
            GtkWidget *reference = gtk_expander_new("Captura de referencia de la plantilla");
            gtk_expander_set_child(GTK_EXPANDER(reference), picture(preview, 170));
            gtk_box_append(GTK_BOX(body), reference);
        }
    }
}

static void delete_response(AdwAlertDialog *dialog, const char *response, gpointer data)
{
    if (!g_str_equal(response, "delete"))
        return;
    g_autofree char *answer = call("delete", theme, NULL, NULL, TRUE);
    if (answer) {
        current = -1;
        wizard = dirty = FALSE;
        render();
        toast("Tema eliminado");
    }
}

static void delete_theme(GtkButton *widget, gpointer data)
{
    AdwAlertDialog *dialog = ADW_ALERT_DIALOG(adw_alert_dialog_new("Eliminar tema", theme));
    adw_alert_dialog_add_responses(dialog, "cancel", "Cancelar", "delete", "Eliminar", NULL);
    adw_alert_dialog_set_response_appearance(dialog, "delete", ADW_RESPONSE_DESTRUCTIVE);
    adw_alert_dialog_set_close_response(dialog, "cancel");
    g_signal_connect(dialog, "response", G_CALLBACK(delete_response), NULL);
    adw_dialog_present(ADW_DIALOG(dialog), GTK_WIDGET(window));
}

static void render(void)
{
    dirty = FALSE;
    GtkWidget *layout = box(GTK_ORIENTATION_HORIZONTAL, 0);
    adw_toast_overlay_set_child(overlay, layout);
    sidebar = box(GTK_ORIENTATION_VERTICAL, 5);
    gtk_widget_set_size_request(sidebar, 212, -1);
    gtk_widget_add_css_class(sidebar, "navigation");
    gtk_box_append(GTK_BOX(layout), sidebar);
    gtk_box_append(GTK_BOX(sidebar), button("Todos los temas", current < 0 ? "nav-selected" : "nav", G_CALLBACK(change_page), GINT_TO_POINTER(-1)));
    if (current >= 0) {
        GtkWidget *side_scroller = gtk_scrolled_window_new();
        gtk_widget_set_vexpand(side_scroller, TRUE);
        gtk_scrolled_window_set_policy(GTK_SCROLLED_WINDOW(side_scroller), GTK_POLICY_NEVER, GTK_POLICY_AUTOMATIC);
        GtkWidget *links = box(GTK_ORIENTATION_VERTICAL, 3);
        gtk_scrolled_window_set_child(GTK_SCROLLED_WINDOW(side_scroller), links);
        gtk_box_append(GTK_BOX(sidebar), side_scroller);
        gtk_box_append(GTK_BOX(links), label(theme, "nav-heading"));
        for (guint i = 0; i < G_N_ELEMENTS(sections); i++) {
            GtkWidget *nav = gtk_button_new();
            GtkWidget *row = box(GTK_ORIENTATION_HORIZONTAL, 10);
            gtk_box_append(GTK_BOX(row), gtk_image_new_from_icon_name(sections[i].icon));
            gtk_box_append(GTK_BOX(row), label(sections[i].title, NULL));
            gtk_button_set_child(GTK_BUTTON(nav), row);
            gtk_widget_add_css_class(nav, (int)i == current ? "nav-selected" : "nav");
            g_signal_connect(nav, "clicked", G_CALLBACK(change_page), GINT_TO_POINTER(i));
            gtk_box_append(GTK_BOX(links), nav);
        }
        if (!original_theme())
            gtk_box_append(GTK_BOX(sidebar), button("Eliminar tema…", "flat", G_CALLBACK(delete_theme), NULL));
    } else {
        GtkWidget *space = box(GTK_ORIENTATION_VERTICAL, 0);
        gtk_widget_set_vexpand(space, TRUE);
        gtk_box_append(GTK_BOX(sidebar), space);
    }
    gtk_box_append(GTK_BOX(sidebar), button("Ubicación de los dotfiles…", "flat", G_CALLBACK(choose_repo), NULL));

    editor = box(GTK_ORIENTATION_VERTICAL, 0);
    gtk_widget_set_hexpand(editor, TRUE);
    gtk_box_append(GTK_BOX(layout), editor);
    GtkWidget *scroll = gtk_scrolled_window_new();
    gtk_widget_set_vexpand(scroll, TRUE);
    gtk_scrolled_window_set_policy(GTK_SCROLLED_WINDOW(scroll), GTK_POLICY_NEVER, GTK_POLICY_AUTOMATIC);
    gtk_box_append(GTK_BOX(editor), scroll);
    AdwClamp *clamp = ADW_CLAMP(adw_clamp_new());
    adw_clamp_set_maximum_size(clamp, 970);
    gtk_scrolled_window_set_child(GTK_SCROLLED_WINDOW(scroll), GTK_WIDGET(clamp));
    body = box(GTK_ORIENTATION_VERTICAL, 15);
    gtk_widget_add_css_class(body, "content");
    adw_clamp_set_child(clamp, body);
    if (current < 0) {
        build_gallery();
        return;
    }

    build_section();
    GtkWidget *footer = box(GTK_ORIENTATION_HORIZONTAL, 9);
    gtk_widget_add_css_class(footer, "footer");
    gtk_box_append(GTK_BOX(editor), footer);
    if (wizard && current > 0)
        gtk_box_append(GTK_BOX(footer), button("Anterior", NULL, G_CALLBACK(change_page), GINT_TO_POINTER(current - 1)));
    if (wizard && current < (int)G_N_ELEMENTS(sections) - 1)
        gtk_box_append(GTK_BOX(footer), button("Guardar y continuar", "suggested-action", G_CALLBACK(change_page), GINT_TO_POINTER(current + 1)));
    GtkWidget *space = box(GTK_ORIENTATION_HORIZONTAL, 0);
    gtk_widget_set_hexpand(space, TRUE);
    gtk_box_append(GTK_BOX(footer), space);
    apply_button = button("Aplicar tema", wizard && current < (int)G_N_ELEMENTS(sections) - 1 ? NULL : "suggested-action", G_CALLBACK(apply), NULL);
    gtk_box_append(GTK_BOX(footer), apply_button);
}

static void create_response(AdwAlertDialog *dialog, const char *response, gpointer data)
{
    if (!g_str_equal(response, "create"))
        return;
    GtkEditable *entry = g_object_get_data(G_OBJECT(dialog), "entry");
    AdwComboRow *combo = g_object_get_data(G_OBJECT(dialog), "combo");
    g_autofree char *name = g_strdup(gtk_editable_get_text(entry));
    g_strstrip(name);
    const char *bases[] = {"neutral", "Eva01", "Eva02"};
    guint selected = adw_combo_row_get_selected(combo);
    g_autofree char *answer = call("create", name, bases[selected < G_N_ELEMENTS(bases) ? selected : 0], NULL, TRUE);
    if (answer) {
        wizard = TRUE;
        select_theme(NULL, name);
    }
}

static void show_create(GtkButton *widget, gpointer data)
{
    AdwAlertDialog *dialog = ADW_ALERT_DIALOG(adw_alert_dialog_new("Crear tema", "Escribe un nombre. La base neutra trae ajustes y fondos iniciales propios."));
    AdwPreferencesGroup *group = ADW_PREFERENCES_GROUP(adw_preferences_group_new());
    AdwEntryRow *entry = ADW_ENTRY_ROW(adw_entry_row_new());
    adw_preferences_row_set_title(ADW_PREFERENCES_ROW(entry), "Nombre");
    adw_preferences_group_add(group, GTK_WIDGET(entry));
    AdwComboRow *combo = ADW_COMBO_ROW(adw_combo_row_new());
    adw_preferences_row_set_title(ADW_PREFERENCES_ROW(combo), "Punto de partida");
    const char *choices[] = {"Base neutra", "Copiar Eva01", "Copiar Eva02", NULL};
    g_autoptr(GtkStringList) model = gtk_string_list_new(choices);
    adw_combo_row_set_model(combo, G_LIST_MODEL(model));
    adw_preferences_group_add(group, GTK_WIDGET(combo));
    adw_alert_dialog_set_extra_child(dialog, GTK_WIDGET(group));
    adw_alert_dialog_add_responses(dialog, "cancel", "Cancelar", "create", "Crear y configurar", NULL);
    adw_alert_dialog_set_close_response(dialog, "cancel");
    adw_alert_dialog_set_response_appearance(dialog, "create", ADW_RESPONSE_SUGGESTED);
    g_object_set_data(G_OBJECT(dialog), "entry", entry);
    g_object_set_data(G_OBJECT(dialog), "combo", combo);
    g_signal_connect(dialog, "response", G_CALLBACK(create_response), NULL);
    adw_dialog_present(ADW_DIALOG(dialog), GTK_WIDGET(window));
}

static gboolean close_window(GtkWindow *widget, gpointer data)
{
    if (busy) {
        toast("Espera a que termine el cambio de tema");
        return TRUE;
    }
    if (dirty && !save_fields())
        return TRUE;
    return FALSE;
}

static void activate(GtkApplication *application, gpointer data)
{
    GtkWindow *existing = gtk_application_get_active_window(application);
    if (existing) {
        gtk_window_present(existing);
        return;
    }
    window = GTK_WINDOW(adw_application_window_new(application));
    gtk_window_set_title(window, "Taller EVA");
    gtk_window_set_default_size(window, 1060, 780);
    gtk_widget_set_size_request(GTK_WIDGET(window), 740, 480);
    g_signal_connect(window, "close-request", G_CALLBACK(close_window), NULL);
    adw_style_manager_set_color_scheme(adw_style_manager_get_default(), ADW_COLOR_SCHEME_FORCE_DARK);
    g_autoptr(GtkCssProvider) css = gtk_css_provider_new();
    gtk_css_provider_load_from_string(css,
        ".navigation {background:#191827; padding:15px 11px; border-right:1px solid #333044;}"
        ".nav,.nav-selected {border-radius:10px; padding:8px 10px; min-height:23px;}"
        ".nav {background:transparent; box-shadow:none;}"
        ".nav:hover {background:#302940;} .nav-selected {background:#3a3051; color:#f5ecff;}"
        ".nav-heading {padding:13px 11px 6px; font-weight:700; color:#d9c5f8;}"
        ".content {padding:23px 25px 28px;} .footer {padding:12px 23px; border-top:1px solid #393445;}"
        ".theme-card {padding:0; border-radius:15px;} .preview {border-radius:12px; background:#242135;}"
        ".caption {padding:12px 15px;} .active-tag {color:#c7f5ab; font-weight:700;}"
        ".suggested-action {background:#a98cfa; color:#1c102c;}"
        ".suggested-action:hover {background:#c3acff;} .suggested-action:disabled {opacity:.6;}");
    gtk_style_context_add_provider_for_display(gtk_widget_get_display(GTK_WIDGET(window)),
        GTK_STYLE_PROVIDER(css), GTK_STYLE_PROVIDER_PRIORITY_APPLICATION);
    AdwToolbarView *frame = ADW_TOOLBAR_VIEW(adw_toolbar_view_new());
    adw_toolbar_view_add_top_bar(frame, adw_header_bar_new());
    overlay = ADW_TOAST_OVERLAY(adw_toast_overlay_new());
    adw_toolbar_view_set_content(frame, GTK_WIDGET(overlay));
    adw_application_window_set_content(ADW_APPLICATION_WINDOW(window), GTK_WIDGET(frame));
    render();
    gtk_window_present(window);
}

int main(int argc, char **argv)
{
    const char *data = g_getenv("TALLER_EVA_DATA");
    backend = g_build_filename(data ? data : "/usr/share/taller-temas-eva", "theme_backend.py", NULL);
    themes = g_build_filename(g_get_home_dir(), ".config", "themes", NULL);
    repo = call("repo", NULL, NULL, NULL, FALSE);
    if (repo)
        g_strchomp(repo);
    else
        repo = g_build_filename(g_get_home_dir(), "dotfiles", NULL);
    g_autoptr(AdwApplication) app = adw_application_new("io.github.jaime2140.TallerEva", G_APPLICATION_DEFAULT_FLAGS);
    g_signal_connect(app, "activate", G_CALLBACK(activate), NULL);
    int status = g_application_run(G_APPLICATION(app), argc, argv);
    g_free(repo);
    g_free(theme);
    g_free(themes);
    g_free(backend);
    return status;
}
