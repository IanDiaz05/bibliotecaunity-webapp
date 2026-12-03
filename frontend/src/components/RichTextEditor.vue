<script setup>
import { computed, onBeforeUnmount, ref, watch } from "vue";
import { EditorContent, useEditor } from "@tiptap/vue-3";
import StarterKit from "@tiptap/starter-kit";
import DOMPurify from "dompurify";
import { Bold, Eye, Heading1, Heading2, Italic, List, ListOrdered, Pencil, Quote } from "@lucide/vue";

// v-model = HTML de la página (editor.getHTML()), que se guarda tal cual.
const model = defineModel({ type: String, default: "" });
const props = defineProps({ label: { type: String, default: "Contenido" } });

const preview = ref(false);

const editor = useEditor({
  content: model.value,
  extensions: [
    // Solo lo que expone la barra: negrita, itálica, listas, H1/H2 y cita.
    // El resto de StarterKit se desactiva para que los atajos de teclado o
    // el pegado no generen etiquetas que el panel no muestra.
    StarterKit.configure({
      heading: { levels: [1, 2] },
      code: false,
      codeBlock: false,
      strike: false,
      underline: false,
      link: false,
      horizontalRule: false,
      // Sin esto Tiptap agrega un <p></p> vacío al final del documento.
      trailingNode: false,
    }),
  ],
  editorProps: {
    attributes: { class: "rich-content px-4 py-3 text-[15px] text-slate-800", "aria-label": props.label },
  },
  onUpdate: ({ editor }) => {
    lastEmitted = editor.getHTML();
    model.value = lastEmitted;
  },
});

// Solo los cambios EXTERNOS del v-model (p. ej. al cargar el libro) se
// inyectan con setContent. Los que emitió el propio editor se ignoran: si se
// comparara contra getHTML(), al escribir rápido el watcher llegaría con un
// HTML ya viejo y revertiría lo último que se tecleó.
let lastEmitted = model.value;
watch(model, (html) => {
  if (!editor.value || html === lastEmitted) return;
  lastEmitted = html;
  editor.value.commands.setContent(html, { emitUpdate: false });
});

onBeforeUnmount(() => editor.value?.destroy());

const tools = [
  { icon: Bold, label: "Negrita", active: "bold", run: (c) => c.toggleBold() },
  { icon: Italic, label: "Itálica", active: "italic", run: (c) => c.toggleItalic() },
  { sep: true },
  { icon: Heading1, label: "Título 1", active: ["heading", { level: 1 }], run: (c) => c.toggleHeading({ level: 1 }) },
  { icon: Heading2, label: "Título 2", active: ["heading", { level: 2 }], run: (c) => c.toggleHeading({ level: 2 }) },
  { sep: true },
  { icon: List, label: "Lista", active: "bulletList", run: (c) => c.toggleBulletList() },
  { icon: ListOrdered, label: "Lista numerada", active: "orderedList", run: (c) => c.toggleOrderedList() },
  { icon: Quote, label: "Cita", active: "blockquote", run: (c) => c.toggleBlockquote() },
];

function isActive(tool) {
  if (!editor.value) return false;
  return Array.isArray(tool.active) ? editor.value.isActive(...tool.active) : editor.value.isActive(tool.active);
}

// Los botones usan @mousedown.prevent para no robarle el foco al editor: si
// el botón se queda con el foco, la selección del navegador y la de Tiptap se
// desincronizan y lo siguiente que se escribe cae fuera de la lista/título.
function apply(tool) {
  tool.run(editor.value.chain().focus()).run();
}

// El HTML solo se renderiza con v-html después de sanitizarlo.
const safeHtml = computed(() => (preview.value ? DOMPurify.sanitize(model.value || "") : ""));
</script>

<template>
  <div class="overflow-hidden rounded-lg border border-slate-300 bg-white focus-within:border-indigo-500 focus-within:ring-2 focus-within:ring-indigo-500/30">
    <div class="flex items-center gap-0.5 border-b border-slate-200 bg-slate-50 px-1.5 py-1" role="toolbar" :aria-label="`Formato de ${label}`">
      <template v-for="(tool, i) in tools" :key="i">
        <span v-if="tool.sep" class="mx-1 h-5 w-px bg-slate-200" aria-hidden="true"></span>
        <button
          v-else
          type="button"
          :title="tool.label"
          :aria-label="tool.label"
          :aria-pressed="isActive(tool)"
          :disabled="preview || !editor"
          class="flex h-8 w-8 items-center justify-center rounded-md text-slate-600 transition hover:bg-slate-200 hover:text-slate-900 disabled:pointer-events-none disabled:opacity-40"
          :class="{ 'bg-indigo-100 text-indigo-700 hover:bg-indigo-100 hover:text-indigo-700': isActive(tool) }"
          @mousedown.prevent
          @click="apply(tool)"
        >
          <component :is="tool.icon" :size="17" aria-hidden="true" />
        </button>
      </template>

      <button
        type="button"
        class="ml-auto inline-flex h-8 items-center gap-1.5 rounded-md px-2.5 text-xs font-medium text-slate-600 transition hover:bg-slate-200 hover:text-slate-900"
        :aria-pressed="preview"
        @click="preview = !preview"
      >
        <component :is="preview ? Pencil : Eye" :size="15" aria-hidden="true" />
        {{ preview ? "Editar" : "Vista previa" }}
      </button>
    </div>

    <EditorContent v-show="!preview" :editor="editor" />
    <div v-if="preview" class="rich-content min-h-[10rem] bg-slate-50/50 px-4 py-3 text-[15px] text-slate-800" v-html="safeHtml"></div>
  </div>
</template>
