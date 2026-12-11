import 'package:flutter/material.dart';

import '../models/file_item.dart';

IconData iconForFile(FileItem f) {
  if (f.isFolder) return Icons.folder_rounded;
  switch (f.extension) {
    case 'pdf':
      return Icons.picture_as_pdf_rounded;
    case 'doc':
    case 'docx':
    case 'txt':
    case 'md':
      return Icons.description_rounded;
    case 'xls':
    case 'xlsx':
    case 'csv':
      return Icons.table_chart_rounded;
    case 'ppt':
    case 'pptx':
      return Icons.slideshow_rounded;
    case 'png':
    case 'jpg':
    case 'jpeg':
    case 'gif':
    case 'webp':
      return Icons.image_rounded;
    case 'mp3':
    case 'wav':
    case 'flac':
    case 'm4a':
      return Icons.music_note_rounded;
    case 'mp4':
    case 'mkv':
    case 'avi':
    case 'mov':
      return Icons.movie_rounded;
    case 'zip':
    case 'rar':
    case '7z':
      return Icons.archive_rounded;
    case 'py':
    case 'dart':
    case 'js':
    case 'json':
    case 'html':
      return Icons.code_rounded;
    default:
      return Icons.insert_drive_file_rounded;
  }
}
