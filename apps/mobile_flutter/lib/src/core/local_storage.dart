import 'package:shared_preferences/shared_preferences.dart';

class LocalStorage {
  static const _emailKey = 'user_email';
  static const _tokenKey = 'access_token';
  static const _businessIdKey = 'active_business_id';

  Future<String?> getEmail() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString(_emailKey);
  }

  Future<String?> getToken() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString(_tokenKey);
  }

  Future<String?> getBusinessId() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString(_businessIdKey);
  }

  Future<void> setBusinessId(String businessId) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_businessIdKey, businessId);
  }

  Future<void> clearBusinessId() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(_businessIdKey);
  }

  Future<void> setSession({
    required String email,
    required String token,
  }) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_emailKey, email);
    await prefs.setString(_tokenKey, token);
  }

  Future<void> clearEmail() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(_emailKey);
    await prefs.remove(_tokenKey);
    await prefs.remove(_businessIdKey);
  }
}
