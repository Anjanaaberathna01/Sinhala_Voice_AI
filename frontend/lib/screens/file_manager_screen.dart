import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/theme.dart';
import '../models/file_item.dart';
import '../providers/settings_provider.dart';
import '../services/api_client.dart';
import '../widgets/file_icon.dart';
import '../widgets/glass_card.dart';
import '../widgets/gradient_button.dart';
import '../widgets/state_views.dart';

class FileManagerScreen extends StatefulWidget {
  const FileManagerScreen({super.key});

  @override
  State<FileManagerScreen> createState() => _FileManagerScreenState();
}

class _FileManagerScreenState extends State<FileManagerScreen> {
  final _search = TextEditingController();
  final List<String> _stack = [];
  List<FileItem> _items = [];
  bool _loading = true;
  bool _searchMode = false;
  String? _error;
  String? _note;

  ApiClient get _api => ApiClient(context.read<SettingsProvider>().baseUrl);

  @override
  void initState() {
    super.initState();
    _loadRoot();
  }

  @override
  void dispose() {
    _search.dispose();
    super.dispose();
  }

  List<FileItem> _sorted(List<FileItem> list) {
    final l = [...list];
    l.sort((a, b) {
      if (a.isFolder != b.isFolder) return a.isFolder ? -1 : 1;
      return a.name.toLowerCase().compareTo(b.name.toLowerCase());
    });
    return l;
  }

  Future<void> _run(Future<List<FileItem>> Function() job) async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final items = await job();
      if (!mounted) return;
      setState(() => _items = items);
    } on ApiException catch (e) {
      if (!mounted) return;
      setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _loadRoot() {
    _stack.clear();
    _searchMode = false;
    return _run(() async {
      final m = await _api.authorizedFiles();
      _note = m['message'] is String ? m['message'] as String : null;
      return _sorted(FileItem.parse(m));
    });
  }

  Future<void> _browse(String path) {
    _searchMode = false;
    return _run(() async {
      final m = await _api.browse(path);
      _note = m['message'] is String ? m['message'] as String : null;
      return _sorted(FileItem.parse(m).where((i) => i.path != path).toList());
    });
  }

  Future<void> _doSearch() {
    final q = _search.text.trim();
    if (q.isEmpty) return _loadRoot();
    _stack.clear();
    _searchMode = true;
    return _run(() async {
      final m = await _api.searchFiles(q);
      _note = m['message'] is String ? m['message'] as String : null;
      return _sorted(FileItem.parse(m['results']));
    });
  }

  Future<void> _reload() {
    if (_searchMode) return _doSearch();
    if (_stack.isNotEmpty) return _browse(_stack.last);
    return _loadRoot();
  }

  void _openFolder(FileItem f) {
    _stack.add(f.path);
    _browse(f.path);
  }

  void _back() {
    if (_searchMode) {
      _search.clear();
      _loadRoot();
      return;
    }
    if (_stack.isEmpty) return;
    _stack.removeLast();
    if (_stack.isEmpty) {
      _loadRoot();
    } else {
      _browse(_stack.last);
    }
  }

  Future<void> _openOnPc(FileItem f) async {
    final messenger = ScaffoldMessenger.of(context);
    final api = _api;
    try {
      final msg = await api.openItem(f.path, f.type);
      messenger.showSnackBar(SnackBar(content: Text(msg)));
    } on ApiException catch (e) {
      messenger.showSnackBar(SnackBar(content: Text(e.message)));
    }
  }

  void _showFile(FileItem f) {
    showModalBottomSheet<void>(
      context: context,
      backgroundColor: AriaColors.bg1,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(28)),
      ),
      builder: (ctx) => Padding(
        padding: const EdgeInsets.fromLTRB(24, 20, 24, 28),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(children: [
              Icon(iconForFile(f), size: 36, color: AriaColors.cyan),
              const SizedBox(width: 12),
              Expanded(
                child: Text(f.name,
                    style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700)),
              ),
            ]),
            const SizedBox(height: 14),
            SelectableText(f.path, style: const TextStyle(color: AriaColors.textDim)),
            if (f.size != null) ...[
              const SizedBox(height: 6),
              Text('${(f.size! / 1024).toStringAsFixed(1)} KB',
                  style: const TextStyle(color: AriaColors.textDim)),
            ],
            const SizedBox(height: 12),
            const Text(
              'This opens the file on the computer that runs the ARIA backend, not on your phone.',
              style: TextStyle(fontSize: 12.5, color: AriaColors.textDim),
            ),
            const SizedBox(height: 18),
            GradientButton(
              label: 'Open on PC',
              icon: Icons.desktop_windows_rounded,
              onPressed: () {
                Navigator.of(ctx).pop();
                _openOnPc(f);
              },
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final inSub = _stack.isNotEmpty || _searchMode;

    Widget body;
    if (_loading) {
      body = const Center(child: CircularProgressIndicator());
    } else if (_error != null) {
      body = Padding(
        padding: const EdgeInsets.all(20),
        child: Align(
          alignment: Alignment.topCenter,
          child: ErrorBanner(message: _error!, onRetry: _reload),
        ),
      );
    } else if (_items.isEmpty) {
      body = EmptyState(
        icon: Icons.folder_off_rounded,
        title: _searchMode ? 'No matches' : 'No authorized files found',
        subtitle: _note ??
            (_searchMode
                ? 'Try a different name.'
                : 'Authorize folders on the ARIA backend to see them here.'),
      );
    } else {
      body = RefreshIndicator(
        onRefresh: _reload,
        child: ListView.separated(
          physics: const AlwaysScrollableScrollPhysics(),
          padding: const EdgeInsets.fromLTRB(20, 8, 20, 20),
          itemCount: _items.length,
          separatorBuilder: (_, __) => const SizedBox(height: 10),
          itemBuilder: (_, i) {
            final f = _items[i];
            return GlassCard(
              radius: 18,
              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
              onTap: () => f.isFolder ? _openFolder(f) : _showFile(f),
              child: Row(
                children: [
                  Container(
                    width: 42,
                    height: 42,
                    decoration: BoxDecoration(
                      borderRadius: BorderRadius.circular(14),
                      color: (f.isFolder ? AriaColors.violet : AriaColors.cyan).fade(.18),
                    ),
                    child: Icon(iconForFile(f),
                        color: f.isFolder ? AriaColors.purple : AriaColors.cyan),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(f.name,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(fontWeight: FontWeight.w600)),
                        Text(f.path,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(fontSize: 12, color: AriaColors.textDim)),
                      ],
                    ),
                  ),
                  if (f.isFolder)
                    const Icon(Icons.chevron_right_rounded, color: AriaColors.textDim),
                ],
              ),
            );
          },
        ),
      );
    }

    return SafeArea(
      bottom: false,
      child: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(20, 14, 8, 8),
            child: Row(
              children: [
                if (inSub)
                  IconButton(onPressed: _back, icon: const Icon(Icons.arrow_back_rounded)),
                Expanded(
                  child: Text(
                    _searchMode
                        ? 'Search results'
                        : (_stack.isEmpty ? 'Files' : _stack.last.split(RegExp(r'[\\/]')).last),
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(fontSize: 26, fontWeight: FontWeight.w800),
                  ),
                ),
                IconButton(onPressed: _reload, icon: const Icon(Icons.refresh_rounded)),
              ],
            ),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(20, 0, 20, 8),
            child: GlassCard(
              radius: 28,
              padding: const EdgeInsets.symmetric(horizontal: 16),
              child: TextField(
                controller: _search,
                textInputAction: TextInputAction.search,
                onSubmitted: (_) => _doSearch(),
                decoration: InputDecoration(
                  border: InputBorder.none,
                  filled: false,
                  icon: const Icon(Icons.search_rounded, color: AriaColors.textDim),
                  hintText: 'Search authorized folders',
                  hintStyle: const TextStyle(color: AriaColors.textDim),
                  suffixIcon: IconButton(
                    icon: const Icon(Icons.arrow_forward_rounded),
                    onPressed: _doSearch,
                  ),
                ),
              ),
            ),
          ),
          Expanded(child: body),
        ],
      ),
    );
  }
}
