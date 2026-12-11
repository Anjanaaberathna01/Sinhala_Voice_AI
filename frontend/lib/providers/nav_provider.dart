import 'package:flutter/foundation.dart';

const int kTabHome = 0;
const int kTabChat = 1;
const int kTabFiles = 2;
const int kTabVoice = 3;
const int kTabSettings = 4;

class NavProvider extends ChangeNotifier {
  int index = kTabHome;

  void go(int i) {
    if (i == index) return;
    index = i;
    notifyListeners();
  }
}
