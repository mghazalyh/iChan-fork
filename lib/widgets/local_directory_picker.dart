import 'dart:io';
import 'package:flutter/material.dart';

/// Local directory browser for the Android media album setting.
class DirectoryPicker extends StatefulWidget {
  const DirectoryPicker({Key key, @required this.rootDirectory}) : super(key: key);
  final Directory rootDirectory;

  static Future<Directory> pick({@required BuildContext context, @required Directory rootDirectory}) {
    if (rootDirectory == null) return Future.value(null);
    return showDialog<Directory>(
      context: context,
      builder: (_) => DirectoryPicker(rootDirectory: rootDirectory),
    );
  }

  @override
  State<DirectoryPicker> createState() => _DirectoryPickerState();
}

class _DirectoryPickerState extends State<DirectoryPicker> {
  Directory _directory;
  Future<List<Directory>> _children;

  @override
  void initState() {
    super.initState();
    _directory = widget.rootDirectory;
    _children = _list(_directory);
  }

  Future<List<Directory>> _list(Directory directory) async {
    final items = await directory.list(followLinks: false).where((entry) => entry is Directory).cast<Directory>().toList();
    items.sort((a, b) => a.path.compareTo(b.path));
    return items;
  }

  void _open(Directory directory) {
    setState(() {
      _directory = directory;
      _children = _list(directory);
    });
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: const Text('Choose media folder'),
      content: SizedBox(
        width: double.maxFinite,
        height: 300,
        child: Column(children: [
          Text(_directory.path),
          if (_directory.path != widget.rootDirectory.path)
            ListTile(leading: const Icon(Icons.arrow_upward), title: const Text('Parent folder'), onTap: () => _open(_directory.parent)),
          Expanded(child: FutureBuilder<List<Directory>>(
            future: _children,
            builder: (context, snapshot) {
              if (snapshot.hasError) return const Center(child: Text('Unable to read this folder'));
              if (!snapshot.hasData) return const Center(child: CircularProgressIndicator());
              return ListView.builder(
                itemCount: snapshot.data.length,
                itemBuilder: (context, index) {
                  final folder = snapshot.data[index];
                  return ListTile(leading: const Icon(Icons.folder), title: Text(folder.path.split(Platform.pathSeparator).last), onTap: () => _open(folder));
                },
              );
            },
          )),
        ]),
      ),
      actions: [
        TextButton(onPressed: () => Navigator.pop(context), child: const Text('Cancel')),
        TextButton(onPressed: () => Navigator.pop(context, _directory), child: const Text('Select')),
      ],
    );
  }
}
