import 'package:falapramim/src/core/api_client.dart';
import 'package:falapramim/src/models/admin_profile.dart';
import 'package:falapramim/src/models/user.dart';

class UserRepository {
  UserRepository(this._client);

  final ApiClient _client;

  Future<Map<String, dynamic>> register({
    required String name,
    required String email,
    required String password,
  }) async {
    final response = await _client.post('/auth/register', {
      'name': name,
      'email': email,
      'password': password,
    });
    return response as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> login({
    required String email,
    required String password,
  }) async {
    final response = await _client.post('/auth/login', {
      'email': email,
      'password': password,
    });
    return response as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> loginWithGoogle({
    required String idToken,
  }) async {
    final response = await _client.post('/auth/google', {'id_token': idToken});
    return response as Map<String, dynamic>;
  }

  Future<void> linkGoogleAccount({required String idToken}) async {
    await _client.post('/auth/google/link', {'id_token': idToken});
  }

  Future<void> logout() async {
    await _client.post('/auth/logout', {});
  }

  Future<UserProfile> getMe() async {
    final response = await _client.get('/me');
    return UserProfile.fromJson(response as Map<String, dynamic>);
  }

  Future<AdminProfile> getAdminProfile() async {
    final response = await _client.get('/admin/profile');
    return AdminProfile.fromJson(response as Map<String, dynamic>);
  }

  Future<void> upgradeAdmin(Map<String, dynamic> payload) async {
    await _client.post('/auth/upgrade-admin', payload);
  }
}
