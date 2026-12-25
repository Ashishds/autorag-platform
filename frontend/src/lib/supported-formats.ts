/** Display labels aligned with backend ParserRegistry extensions. */
export const SUPPORTED_FORMAT_LABELS = [
  "PDF",
  "DOCX",
  "PPTX",
  "CSV",
  "XLSX",
  "TXT",
  "PNG",
  "JPG",
] as const;

export const FILE_ACCEPT =
  ".txt,.pdf,.md,.docx,.pptx,.csv,.json,.png,.jpg,.jpeg,.xlsx,text/*,application/pdf,application/vnd.openxmlformats-officedocument.presentationml.presentation,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet";
