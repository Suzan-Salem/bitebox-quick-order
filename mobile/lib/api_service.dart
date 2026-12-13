import 'dart:convert';
import 'package:http/http.dart' as http;

const String baseUrl =
    String.fromEnvironment('API_BASE_URL', defaultValue: 'http://10.0.2.2:8000');

class ApiException implements Exception {
  final String message;
  ApiException(this.message);
  @override
  String toString() => message;
}

class MenuItem {
  final int id;
  final String name;
  final double price;
  final int stock;
  final bool available;

  MenuItem({
    required this.id,
    required this.name,
    required this.price,
    required this.stock,
    required this.available,
  });

  // TODO: match these keys to /docs
    factory MenuItem.fromJson(Map<String, dynamic> j) => MenuItem(
        id: j['id'],
        name: j['name'],
        price: (j['price'] as num).toDouble(),
        stock: j['stock_qty'] ?? 0,
        available: j['is_available'] ?? true,
      );
}

class OrderResult {
  final int id;
  final String status;
  final double total;
  OrderResult({required this.id, required this.status, required this.total});

  factory OrderResult.fromJson(Map<String, dynamic> j) => OrderResult(
        id: j['id'],
        status: j['status'] ?? 'pending',
        total: ((j['total'] ?? 0) as num).toDouble(),
      );
}

class ApiService {
  static const _timeout = Duration(seconds: 8);
  static const _headers = {'Content-Type': 'application/json'};

  String _errorText(http.Response r) {
    try {
      final body = jsonDecode(r.body);
      final d = body['detail'];
      if (d is String) return d;
      if (d is List && d.isNotEmpty) return d.first['msg'].toString();
    } catch (_) {}
    return 'Request failed (${r.statusCode})';
  }

  Future<http.Response> _run(Future<http.Response> Function() call) async {
    try {
      return await call().timeout(_timeout);
    } catch (_) {
      throw ApiException('Cannot reach server. Check Wi-Fi and that Docker is running.');
    }
  }

  Future<List<MenuItem>> getMenu() async {
    final r = await _run(() => http.get(Uri.parse('$baseUrl/menu'))); // TODO route
    if (r.statusCode != 200) throw ApiException(_errorText(r));
    final list = jsonDecode(r.body) as List;
    return list.map((e) => MenuItem.fromJson(e)).toList();
  }

    Future<void> setAvailability(int itemId, bool available) async {
    final r = await _run(() => http.patch(
          Uri.parse('$baseUrl/menu/$itemId/availability'),
          headers: _headers,
          body: jsonEncode({'is_available': available}),
        ));
    if (r.statusCode != 200) throw ApiException(_errorText(r));
  }

  Future<OrderResult> placeOrder(int itemId, int quantity, String pickupTime) async {
    final r = await _run(() => http.post( // TODO route and body
          Uri.parse('$baseUrl/orders'),
          headers: _headers,
          body: jsonEncode({
            'item_id': itemId,
            'quantity': quantity,
            'pickup_time': pickupTime,
          }),
        ));
    if (r.statusCode != 200 && r.statusCode != 201) throw ApiException(_errorText(r));
    return OrderResult.fromJson(jsonDecode(r.body));
  }

  Future<OrderResult> getOrder(int orderId) async {
    final r = await _run(() => http.get(Uri.parse('$baseUrl/orders/$orderId')));
    if (r.statusCode == 404) throw ApiException('Order not found');
    if (r.statusCode != 200) throw ApiException(_errorText(r));
    return OrderResult.fromJson(jsonDecode(r.body));
  }
}