
import 'package:flutter/material.dart';
import 'screens/home_screen.dart';

void main() {
  runApp(const BiteBoxApp());
}

class BiteBoxApp extends StatelessWidget {
  const BiteBoxApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      debugShowCheckedModeBanner: false,
      title: 'BiteBox',
      theme: ThemeData(
        useMaterial3: true,
        colorScheme: ColorScheme.fromSeed(
          seedColor: const Color(0xFFE87532),
        ),
        scaffoldBackgroundColor:
            const Color(0xFFFFF8F0),
      ),
      home: const HomeScreen(),
    );
  }
}
