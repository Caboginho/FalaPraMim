import 'package:flutter/foundation.dart';
import 'dart:math';

import 'package:falapramim/src/core/api_client.dart';
import 'package:falapramim/src/core/local_storage.dart';
import 'package:falapramim/src/models/order.dart';
import 'package:falapramim/src/models/business.dart';
import 'package:falapramim/src/models/product.dart';
import 'package:falapramim/src/models/user.dart';
import 'package:falapramim/src/repositories/admin_repository.dart';
import 'package:falapramim/src/repositories/business_repository.dart';
import 'package:falapramim/src/repositories/order_repository.dart';
import 'package:falapramim/src/repositories/product_repository.dart';
import 'package:falapramim/src/repositories/purchase_repository.dart';
import 'package:falapramim/src/repositories/raw_material_repository.dart';
import 'package:falapramim/src/repositories/supplier_repository.dart';
import 'package:falapramim/src/repositories/sync_repository.dart';
import 'package:falapramim/src/repositories/user_repository.dart';

class CartItem {
  CartItem({required this.product, required this.quantity});

  final Product product;
  int quantity;

  int get totalCents => product.priceCents * quantity;
}

class AppState extends ChangeNotifier {
  AppState({LocalStorage? storage, ApiClient? apiClient})
    : _storage = storage ?? LocalStorage(),
      _client = apiClient ?? ApiClient(baseUrl: _defaultBaseUrl()) {
    _productRepository = ProductRepository(_client);
    _businessRepository = BusinessRepository(_client);
    _orderRepository = OrderRepository(_client);
    _userRepository = UserRepository(_client);
    _syncRepository = SyncRepository(_client);
    _adminRepository = AdminRepository(_client);
    _rawMaterialRepository = RawMaterialRepository(_client);
    _purchaseRepository = PurchaseRepository(_client);
    _supplierRepository = SupplierRepository(_client);
    _init();
  }

  final LocalStorage _storage;
  final ApiClient _client;
  late final ProductRepository _productRepository;
  late final BusinessRepository _businessRepository;
  late final OrderRepository _orderRepository;
  late final UserRepository _userRepository;
  late final SyncRepository _syncRepository;
  late final AdminRepository _adminRepository;
  late final RawMaterialRepository _rawMaterialRepository;
  late final PurchaseRepository _purchaseRepository;
  late final SupplierRepository _supplierRepository;

  bool _initialized = false;
  String? _email;
  String? _userId;
  String? _role;
  String? _businessName;
  String? _activeBusinessId;
  bool _hasLegacySellerProfile = false;
  List<Business> _businesses = [];
  String? _pendingCheckoutKey;
  final List<CartItem> _cart = [];
  int _productsVersion = 0;
  int _ordersVersion = 0;

  bool get isInitialized => _initialized;
  String? get email => _email;
  String? get userId => _userId;
  bool get isLoggedIn => _email != null && _email!.isNotEmpty;
  bool get isAdmin => _role == 'admin';
  bool get isBusinessManager => activeBusiness?.canManage ?? false;
  bool get hasCourierMembership =>
      isLoggedIn &&
      _businesses.any(
        (business) => business.isActive && business.memberRole == 'courier',
      );
  bool get hasLegacySellerProfile => _hasLegacySellerProfile;
  String? get role => _role;
  String? get businessName => _businessName;
  String? get activeBusinessId => _activeBusinessId;
  Business? get activeBusiness {
    for (final business in _businesses) {
      if (business.id == _activeBusinessId && business.isActive) {
        return business;
      }
    }
    return null;
  }

  List<Business> get businesses => List.unmodifiable(_businesses);
  List<CartItem> get cartItems => List.unmodifiable(_cart);
  int get productsVersion => _productsVersion;
  int get ordersVersion => _ordersVersion;
  ProductRepository get productRepository => _productRepository;
  BusinessRepository get businessRepository => _businessRepository;
  OrderRepository get orderRepository => _orderRepository;
  SyncRepository get syncRepository => _syncRepository;
  UserRepository get userRepository => _userRepository;
  AdminRepository get adminRepository => _adminRepository;
  RawMaterialRepository get rawMaterialRepository => _rawMaterialRepository;
  PurchaseRepository get purchaseRepository => _purchaseRepository;
  SupplierRepository get supplierRepository => _supplierRepository;

  static String _defaultBaseUrl() {
    const override = String.fromEnvironment('API_BASE_URL');
    if (override.isNotEmpty) {
      return override;
    }
    if (kIsWeb) {
      return 'http://localhost:8000';
    }
    if (defaultTargetPlatform == TargetPlatform.android) {
      return 'http://10.0.2.2:8000';
    }
    return 'http://localhost:8000';
  }

  Future<void> _init() async {
    _email = await _storage.getEmail();
    _client.accessToken = await _storage.getToken();
    _activeBusinessId = await _storage.getBusinessId();
    _client.activeBusinessId = _activeBusinessId;
    if (_client.accessToken != null) {
      await _refreshProfile();
    } else {
      _email = null;
    }
    _initialized = true;
    notifyListeners();
  }

  Future<void> login(String email, String password) async {
    final response = await _userRepository.login(
      email: email,
      password: password,
    );
    await _saveSession(response);
    await _refreshProfile();
    notifyListeners();
  }

  Future<void> loginWithGoogle(String idToken) async {
    final response = await _userRepository.loginWithGoogle(idToken: idToken);
    await _saveSession(response);
    await _refreshProfile();
    notifyListeners();
  }

  Future<void> linkGoogleAccount(String idToken) async {
    await _userRepository.linkGoogleAccount(idToken: idToken);
  }

  Future<void> register({
    required String name,
    required String email,
    required String password,
  }) async {
    final response = await _userRepository.register(
      name: name,
      email: email,
      password: password,
    );
    await _saveSession(response);
    await _refreshProfile();
    notifyListeners();
  }

  Future<void> _saveSession(Map<String, dynamic> response) async {
    final user = response['user'] as Map<String, dynamic>;
    _email = user['email'] as String;
    _userId = user['id'] as String?;
    _role = user['role'] as String;
    _client.accessToken = response['access_token'] as String;
    await _storage.setSession(email: _email!, token: _client.accessToken!);
  }

  Future<void> logout() async {
    if (_client.accessToken != null) {
      try {
        await _userRepository.logout();
      } catch (_) {
        // A sessão local também precisa ser removida se a API estiver offline.
      }
    }
    _email = null;
    _userId = null;
    _client.accessToken = null;
    _role = null;
    _businessName = null;
    _activeBusinessId = null;
    _client.activeBusinessId = null;
    _businesses = [];
    _hasLegacySellerProfile = false;
    _pendingCheckoutKey = null;
    _cart.clear();
    await _storage.clearEmail();
    notifyListeners();
  }

  Future<void> _refreshProfile() async {
    if (_email == null || _email!.isEmpty) {
      _userId = null;
      _role = null;
      _businessName = null;
      return;
    }
    try {
      final profile = await _userRepository.getMe();
      _userId = profile.id;
      _role = profile.role;
      await _loadBusinesses();
      if (_role == 'admin') {
        await _loadBusinessName();
      } else {
        _hasLegacySellerProfile = false;
        _businessName = activeBusiness?.publicName;
      }
    } on ApiException catch (error) {
      if (error.statusCode == 401) {
        _email = null;
        _client.accessToken = null;
        await _storage.clearEmail();
      }
      _role = null;
      _businessName = null;
    } catch (_) {
      _role = null;
      _businessName = null;
    }
  }

  Future<UserProfile?> refreshProfile() async {
    if (_email == null || _email!.isEmpty) {
      return null;
    }
    try {
      final profile = await _userRepository.getMe();
      _userId = profile.id;
      _role = profile.role;
      await _loadBusinesses();
      if (_role == 'admin') {
        await _loadBusinessName();
      } else {
        _hasLegacySellerProfile = false;
        _businessName = activeBusiness?.publicName;
      }
      notifyListeners();
      return profile;
    } catch (_) {
      _businessName = null;
      return null;
    }
  }

  Future<void> _loadBusinessName() async {
    try {
      final profile = await _userRepository.getAdminProfile();
      _hasLegacySellerProfile = true;
      _businessName = activeBusiness?.publicName ?? profile.businessName;
    } catch (_) {
      _hasLegacySellerProfile = false;
      _businessName = activeBusiness?.publicName;
    }
  }

  Future<void> _loadBusinesses() async {
    try {
      _businesses = await _businessRepository.listMine();
      final active = _businesses.where((item) => item.isActive).toList();
      if (!active.any((item) => item.id == _activeBusinessId)) {
        _activeBusinessId = active.length == 1 ? active.single.id : null;
      }
      _client.activeBusinessId = _activeBusinessId;
      if (_activeBusinessId != null) {
        await _storage.setBusinessId(_activeBusinessId!);
        _businessName = activeBusiness?.publicName;
      } else {
        await _storage.clearBusinessId();
        _businessName = null;
      }
    } catch (_) {
      _businesses = [];
      _activeBusinessId = null;
      _client.activeBusinessId = null;
    }
  }

  Future<void> refreshBusinesses() async {
    await _loadBusinesses();
    notifyListeners();
  }

  Future<Business> createBusiness({
    required String publicName,
    String? legalName,
  }) async {
    final business = await _businessRepository.create(
      publicName: publicName,
      legalName: legalName,
    );
    _businesses = [..._businesses, business];
    await selectBusiness(business.id, notify: false);
    notifyListeners();
    return business;
  }

  Future<void> acceptBusinessInvitation(Business invitation) async {
    await _businessRepository.accept(
      businessId: invitation.id,
      membershipId: invitation.membershipId,
    );
    await _loadBusinesses();
    if (activeBusiness == null) {
      await selectBusiness(invitation.id, notify: false);
    }
    notifyListeners();
  }

  Future<void> selectBusiness(String? businessId, {bool notify = true}) async {
    if (businessId != null &&
        !_businesses.any((item) => item.id == businessId && item.isActive)) {
      return;
    }
    _activeBusinessId = businessId;
    _client.activeBusinessId = businessId;
    _businessName = activeBusiness?.publicName;
    if (businessId == null) {
      await _storage.clearBusinessId();
    } else {
      await _storage.setBusinessId(businessId);
    }
    _productsVersion += 1;
    _ordersVersion += 1;
    if (notify) notifyListeners();
  }

  Future<void> upgradeToAdmin(Map<String, dynamic> payload) async {
    await _userRepository.upgradeAdmin(payload);
    await refreshProfile();
  }

  String? addToCart(Product product) {
    if (_cart.isNotEmpty &&
        _cart.first.product.businessId != product.businessId) {
      return 'Cada pedido pode incluir itens de apenas um negócio.';
    }
    final currentItems = _cart.where((item) => item.product.id == product.id);
    final currentItem = currentItems.isEmpty ? null : currentItems.first;
    final currentQuantity = currentItem?.quantity ?? 0;
    if (product.kind == 'product' &&
        currentQuantity + 1 > product.availableStockQty) {
      return 'Não há mais unidades disponíveis deste produto.';
    }
    _pendingCheckoutKey = null;
    final existing = _cart
        .where((item) => item.product.id == product.id)
        .toList();
    if (existing.isNotEmpty) {
      existing.first.quantity += 1;
    } else {
      _cart.add(CartItem(product: product, quantity: 1));
    }
    notifyListeners();
    return null;
  }

  void updateQuantity(Product product, int quantity) {
    final index = _cart.indexWhere((item) => item.product.id == product.id);
    if (index == -1) {
      return;
    }
    if (quantity <= 0) {
      _cart.removeAt(index);
    } else {
      if (_cart[index].product.kind == 'product' &&
          quantity > _cart[index].product.availableStockQty) {
        return;
      }
      _cart[index].quantity = quantity;
    }
    _pendingCheckoutKey = null;
    notifyListeners();
  }

  void clearCart() {
    _cart.clear();
    _pendingCheckoutKey = null;
    notifyListeners();
  }

  void bumpProducts() {
    _productsVersion += 1;
    notifyListeners();
  }

  void bumpOrders() {
    _ordersVersion += 1;
    notifyListeners();
  }

  int get cartTotalCents {
    return _cart.fold(0, (total, item) => total + item.totalCents);
  }

  String get cartCurrency =>
      _cart.isEmpty ? 'BRL' : _cart.first.product.currency;

  Future<Order?> checkout({
    required String deliveryMethod,
    required String paymentPlan,
    String? shippingAddress,
    double? shippingLatitude,
    double? shippingLongitude,
    DateTime? appointmentStartAt,
  }) async {
    if (_cart.isEmpty) {
      return null;
    }
    final items = _cart
        .map(
          (item) => {'product_id': item.product.id, 'quantity': item.quantity},
        )
        .toList();
    _pendingCheckoutKey ??= _newCheckoutKey();
    final order = await _orderRepository.createOrder(
      items,
      deliveryMethod: deliveryMethod,
      paymentPlan: paymentPlan,
      shippingAddress: shippingAddress,
      shippingLatitude: shippingLatitude,
      shippingLongitude: shippingLongitude,
      appointmentStartAt: appointmentStartAt,
      idempotencyKey: _pendingCheckoutKey!,
    );
    _pendingCheckoutKey = null;
    _cart.clear();
    _ordersVersion += 1;
    notifyListeners();
    return order;
  }

  Future<Order> cancelOrder(String orderId) async {
    final order = await _orderRepository.cancelOrder(orderId);
    _ordersVersion += 1;
    notifyListeners();
    return order;
  }

  String _newCheckoutKey() {
    final random = Random.secure().nextInt(1 << 32).toRadixString(16);
    return 'checkout-${DateTime.now().microsecondsSinceEpoch}-$random';
  }
}
