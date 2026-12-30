import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'package:falapramim/src/core/api_client.dart';
import 'package:falapramim/src/core/app_state.dart';
import 'package:falapramim/src/core/ui_components.dart';
import 'package:falapramim/src/core/ui_helpers.dart';
import 'package:falapramim/src/features/cart/cart_screen.dart';
import 'package:falapramim/src/models/product.dart';

class CatalogScreen extends StatefulWidget {
  const CatalogScreen({super.key});

  @override
  State<CatalogScreen> createState() => _CatalogScreenState();
}

class _CatalogScreenState extends State<CatalogScreen>
    with WidgetsBindingObserver {
  Future<List<Product>>? _future;
  String _filter = 'all';
  final TextEditingController _searchController = TextEditingController();
  int _lastProductsVersion = 0;
  Timer? _autoRefreshTimer;
  bool _isRefreshing = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _autoRefreshTimer = Timer.periodic(
      const Duration(seconds: 30),
      (_) => _refreshIfIdle(),
    );
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final state = context.read<AppState>();
    _lastProductsVersion = state.productsVersion;
    _future ??= _loadProducts();
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _autoRefreshTimer?.cancel();
    _searchController.dispose();
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      _refreshIfIdle();
    }
  }

  Future<List<Product>> _loadProducts() {
    final state = context.read<AppState>();
    return state.productRepository.getProducts(
      kind: _filter == 'all' ? null : _filter,
      isActive: true,
      search: _searchController.text.trim(),
    );
  }

  Future<void> _refreshIfIdle() async {
    if (_isRefreshing || !mounted) {
      return;
    }
    await _refresh();
  }

  Future<void> _refresh() async {
    _isRefreshing = true;
    setState(() {
      _future = _loadProducts();
    });
    await _future;
    if (mounted) {
      _isRefreshing = false;
    }
  }

  @override
  Widget build(BuildContext context) {
    // Catalogo principal com filtros, busca e carrinho flutuante.
    final state = context.watch<AppState>();
    if (state.productsVersion != _lastProductsVersion) {
      _lastProductsVersion = state.productsVersion;
      _future = _loadProducts();
    }
    return Stack(
      children: [
        RefreshIndicator(
          onRefresh: _refresh,
          child: CustomScrollView(
            slivers: [
              SliverToBoxAdapter(child: _buildHero(context)),
              SliverToBoxAdapter(child: _buildSectionHeader()),
              SliverToBoxAdapter(child: _buildSearch()),
              SliverToBoxAdapter(child: _buildFilters()),
              SliverPadding(
                padding: const EdgeInsets.symmetric(
                  horizontal: 16,
                  vertical: 12,
                ),
                sliver: FutureBuilder<List<Product>>(
                  future: _future,
                  builder: (context, snapshot) {
                    if (snapshot.connectionState == ConnectionState.waiting) {
                      return const SliverToBoxAdapter(
                        child: Center(child: CircularProgressIndicator()),
                      );
                    }
                    if (snapshot.hasError) {
                      final message = snapshot.error is ApiException
                          ? (snapshot.error as ApiException).message
                          : 'Erro ao carregar produtos.';
                      return SliverToBoxAdapter(
                        child: Center(child: Text(message)),
                      );
                    }
                    final products = snapshot.data ?? [];
                    if (products.isEmpty) {
                      return const SliverToBoxAdapter(
                        child: Center(
                          child: Text('Nenhum produto disponivel.'),
                        ),
                      );
                    }
                    return SliverLayoutBuilder(
                      builder: (context, constraints) {
                        final width = constraints.crossAxisExtent;
                        final crossAxisCount = width >= 1100
                            ? 4
                            : width >= 800
                            ? 3
                            : width >= 600
                            ? 2
                            : 1;
                        return SliverGrid(
                          gridDelegate:
                              SliverGridDelegateWithFixedCrossAxisCount(
                                crossAxisCount: crossAxisCount,
                                crossAxisSpacing: 16,
                                mainAxisSpacing: 16,
                                childAspectRatio: 0.75,
                              ),
                          delegate: SliverChildBuilderDelegate((
                            context,
                            index,
                          ) {
                            final product = products[index];
                            return _ProductCard(
                              product: product,
                              onAdd: () {
                                final error = context
                                    .read<AppState>()
                                    .addToCart(product);
                                if (error != null) showMessage(context, error);
                              },
                              onDetails: () => _showDetails(product),
                            );
                          }, childCount: products.length),
                        );
                      },
                    );
                  },
                ),
              ),
              const SliverToBoxAdapter(child: SizedBox(height: 100)),
            ],
          ),
        ),
        _buildFloatingCart(context),
      ],
    );
  }

  Widget _buildHero(BuildContext context) {
    final isWide = MediaQuery.of(context).size.width >= 800;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 32),
      decoration: const BoxDecoration(
        gradient: LinearGradient(
          colors: [Color(0xFFDA291C), Color(0xFF9D2235)],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
      ),
      child: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 1100),
          child: isWide
              ? Row(
                  children: [
                    Expanded(child: _buildHeroText()),
                    const SizedBox(width: 32),
                    Expanded(child: _buildHeroImage()),
                  ],
                )
              : Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    _buildHeroText(),
                    const SizedBox(height: 24),
                    _buildHeroImage(),
                  ],
                ),
        ),
      ),
    );
  }

  Widget _buildHeroText() {
    return const Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Compre, contrate e acompanhe em um so lugar',
          style: TextStyle(
            color: Colors.white,
            fontSize: 28,
            fontWeight: FontWeight.bold,
          ),
        ),
        SizedBox(height: 12),
        Text(
          'Encontre produtos, servicos e profissionais de negocios locais.',
          style: TextStyle(color: Colors.white70, fontSize: 16),
        ),
      ],
    );
  }

  Widget _buildHeroImage() {
    return Container(
      height: 220,
      decoration: BoxDecoration(
        color: Colors.white.withValues(alpha: 0.1),
        borderRadius: BorderRadius.circular(16),
      ),
      child: const Center(
        child: Icon(Icons.storefront, size: 80, color: Colors.white30),
      ),
    );
  }

  Widget _buildSectionHeader() {
    return const Padding(
      padding: EdgeInsets.fromLTRB(16, 24, 16, 8),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'O que voce procura?',
            style: TextStyle(fontSize: 22, fontWeight: FontWeight.bold),
          ),
          SizedBox(height: 4),
          Text(
            'Escolha produtos ou servicos de um negocio.',
            style: TextStyle(color: Color(0xFF757575)),
          ),
        ],
      ),
    );
  }

  Widget _buildFilters() {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
      child: Wrap(
        spacing: 8,
        children: [
          _FilterChip(
            label: 'Todos',
            isActive: _filter == 'all',
            onTap: () => _setFilter('all'),
          ),
          _FilterChip(
            label: 'Kits',
            isActive: _filter == 'product',
            onTap: () => _setFilter('product'),
          ),
          _FilterChip(
            label: 'Servicos',
            isActive: _filter == 'service',
            onTap: () => _setFilter('service'),
          ),
        ],
      ),
    );
  }

  Widget _buildSearch() {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
      child: AppTextField(
        controller: _searchController,
        prefixIcon: Icons.search,
        hint: 'Buscar produtos e servicos',
        onSubmitted: (_) => _refresh(),
      ),
    );
  }

  void _setFilter(String value) {
    setState(() {
      _filter = value;
      _future = _loadProducts();
    });
  }

  Widget _buildFloatingCart(BuildContext context) {
    final state = context.watch<AppState>();
    if (state.cartItems.isEmpty) {
      return const SizedBox.shrink();
    }
    return Positioned(
      right: 16,
      bottom: 16,
      child: Material(
        elevation: 6,
        borderRadius: BorderRadius.circular(16),
        child: Container(
          padding: const EdgeInsets.all(12),
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.circular(16),
          ),
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text('Orcamento'),
                  Text(
                    formatCurrency(
                      state.cartTotalCents,
                      currency: state.cartCurrency,
                    ),
                    style: const TextStyle(
                      fontWeight: FontWeight.bold,
                      color: Color(0xFFDA291C),
                    ),
                  ),
                ],
              ),
              const SizedBox(width: 12),
              PrimaryButton(
                onPressed: () => _openCart(context),
                label: 'Ver carrinho',
                fullWidth: false,
              ),
            ],
          ),
        ),
      ),
    );
  }

  Future<void> _openCart(BuildContext context) async {
    await showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (_) => const _CartSheet(),
    );
  }

  void _showDetails(Product product) {
    showDialog<void>(
      context: context,
      builder: (_) => _ProductDetailsDialog(product: product),
    );
  }
}

class _FilterChip extends StatelessWidget {
  const _FilterChip({
    required this.label,
    required this.isActive,
    required this.onTap,
  });

  final String label;
  final bool isActive;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return ChoiceChip(
      label: Text(label),
      selected: isActive,
      onSelected: (_) => onTap(),
    );
  }
}

class _ProductCard extends StatelessWidget {
  const _ProductCard({
    required this.product,
    required this.onAdd,
    required this.onDetails,
  });

  final Product product;
  final VoidCallback onAdd;
  final VoidCallback onDetails;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            height: 160,
            decoration: const BoxDecoration(
              color: Color(0xFFF5F5F5),
              borderRadius: BorderRadius.vertical(top: Radius.circular(12)),
            ),
            child: Stack(
              children: [
                Positioned.fill(
                  child: product.imageUrls.isNotEmpty
                      ? ClipRRect(
                          borderRadius: const BorderRadius.vertical(
                            top: Radius.circular(12),
                          ),
                          child: Image.network(
                            product.imageUrls.first,
                            fit: BoxFit.cover,
                            errorBuilder: (_, __, ___) => const Center(
                              child: Icon(
                                Icons.inventory_2_outlined,
                                size: 48,
                                color: Colors.black26,
                              ),
                            ),
                          ),
                        )
                      : const Center(
                          child: Icon(
                            Icons.inventory_2_outlined,
                            size: 48,
                            color: Colors.black26,
                          ),
                        ),
                ),
                Positioned(
                  top: 12,
                  left: 12,
                  child: Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 8,
                      vertical: 4,
                    ),
                    decoration: BoxDecoration(
                      color: const Color(0xFFFFC72C),
                      borderRadius: BorderRadius.circular(6),
                    ),
                    child: Text(
                      product.kind.toUpperCase(),
                      style: const TextStyle(
                        fontSize: 11,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                  ),
                ),
              ],
            ),
          ),
          Padding(
            padding: const EdgeInsets.all(12),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  product.name,
                  style: const TextStyle(
                    fontWeight: FontWeight.w600,
                    fontSize: 16,
                  ),
                ),
                const SizedBox(height: 6),
                Text(
                  product.description ?? 'Mais informacoes com o negocio.',
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(
                    color: Color(0xFF757575),
                    fontSize: 12,
                  ),
                ),
                const SizedBox(height: 12),
                Text(
                  formatCurrency(
                    product.priceCents,
                    currency: product.currency,
                  ),
                  style: const TextStyle(
                    fontWeight: FontWeight.bold,
                    color: Color(0xFFDA291C),
                    fontSize: 18,
                  ),
                ),
                const SizedBox(height: 12),
                Row(
                  children: [
                    Expanded(
                      child: PrimaryButton(
                        onPressed: onAdd,
                        label: 'Adicionar',
                      ),
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: SecondaryButton(
                        onPressed: onDetails,
                        label: 'Detalhes',
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _CartSheet extends StatelessWidget {
  const _CartSheet();

  @override
  Widget build(BuildContext context) {
    return DraggableScrollableSheet(
      initialChildSize: 0.75,
      minChildSize: 0.5,
      maxChildSize: 0.95,
      builder: (context, scrollController) {
        return Container(
          decoration: const BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
          ),
          child: SafeArea(
            child: Column(
              children: [
                Container(
                  width: 40,
                  height: 4,
                  margin: const EdgeInsets.only(top: 8, bottom: 12),
                  decoration: BoxDecoration(
                    color: Colors.black26,
                    borderRadius: BorderRadius.circular(2),
                  ),
                ),
                const Padding(
                  padding: EdgeInsets.symmetric(horizontal: 16),
                  child: Row(
                    children: [
                      Icon(Icons.shopping_cart),
                      SizedBox(width: 8),
                      Text(
                        'Meu Carrinho',
                        style: TextStyle(
                          fontWeight: FontWeight.bold,
                          fontSize: 16,
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 8),
                Expanded(child: CartScreen(scrollController: scrollController)),
              ],
            ),
          ),
        );
      },
    );
  }
}

class _ProductDetailsDialog extends StatelessWidget {
  const _ProductDetailsDialog({required this.product});

  final Product product;

  @override
  Widget build(BuildContext context) {
    final mediaItems = _buildMediaItems();
    final steps = _buildWorkflowSteps();
    return Dialog(
      insetPadding: const EdgeInsets.all(16),
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 900),
        child: SingleChildScrollView(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: LayoutBuilder(
              builder: (context, constraints) {
                final isWide = constraints.maxWidth > 600;
                return isWide
                    ? Row(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Expanded(
                            child: _ProductMediaCarousel(items: mediaItems),
                          ),
                          const SizedBox(width: 24),
                          Expanded(
                            child: _buildInfo(
                              context,
                              steps: steps,
                              mediaItems: mediaItems,
                            ),
                          ),
                        ],
                      )
                    : Column(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          _ProductMediaCarousel(items: mediaItems),
                          const SizedBox(height: 16),
                          _buildInfo(
                            context,
                            steps: steps,
                            mediaItems: mediaItems,
                          ),
                        ],
                      );
              },
            ),
          ),
        ),
      ),
    );
  }

  List<_MediaItem> _buildMediaItems() {
    final items = <_MediaItem>[
      ...product.imageUrls.map((url) => _MediaItem.image(url)),
      ...product.videoUrls.map((url) => _MediaItem.video(url)),
    ];
    if (items.isNotEmpty) {
      return items;
    }
    return [_MediaItem.placeholder()];
  }

  List<String> _buildWorkflowSteps() {
    final steps = <String>[];
    for (final item in product.defaultWorkflowTemplate) {
      final title = item['title']?.toString().trim();
      if (title != null && title.isNotEmpty) {
        steps.add(title);
      }
    }
    return steps;
  }

  Widget _buildInfo(
    BuildContext context, {
    required List<String> steps,
    required List<_MediaItem> mediaItems,
  }) {
    final hasIngredients = product.ingredients.isNotEmpty;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          product.kind.toUpperCase(),
          style: const TextStyle(color: Color(0xFF757575), fontSize: 12),
        ),
        const SizedBox(height: 8),
        Text(
          product.name,
          style: const TextStyle(fontSize: 22, fontWeight: FontWeight.bold),
        ),
        const SizedBox(height: 8),
        Text(
          formatCurrency(product.priceCents, currency: product.currency),
          style: const TextStyle(
            fontSize: 24,
            color: Color(0xFFDA291C),
            fontWeight: FontWeight.bold,
          ),
        ),
        const SizedBox(height: 12),
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            if (product.category != null && product.category!.isNotEmpty)
              _MetaChip(label: product.category!),
            if (product.businessName != null &&
                product.businessName!.isNotEmpty)
              _MetaChip(label: product.businessName!),
            if (product.kind == 'product')
              _MetaChip(label: 'Disponível ${product.availableStockQty}'),
            if (product.featured) const _MetaChip(label: 'Destaque'),
          ],
        ),
        const SizedBox(height: 12),
        Text(
          product.description ?? 'Mais informacoes com o negocio.',
          style: const TextStyle(height: 1.5),
        ),
        if (steps.isNotEmpty) ...[
          const SizedBox(height: 12),
          const Text(
            'Etapas / Receita',
            style: TextStyle(fontWeight: FontWeight.bold),
          ),
          const SizedBox(height: 6),
          ...steps.map(
            (step) => Padding(
              padding: const EdgeInsets.only(bottom: 6),
              child: Row(
                children: [
                  const Icon(
                    Icons.check_circle,
                    size: 18,
                    color: Color(0xFF2B2B2B),
                  ),
                  const SizedBox(width: 8),
                  Expanded(child: Text(step)),
                ],
              ),
            ),
          ),
        ],
        if (hasIngredients) ...[
          const SizedBox(height: 12),
          const Text('Insumos', style: TextStyle(fontWeight: FontWeight.bold)),
          const SizedBox(height: 6),
          ...product.ingredients.map(
            (item) => Padding(
              padding: const EdgeInsets.only(bottom: 6),
              child: Row(
                children: [
                  const Icon(
                    Icons.inventory_2_outlined,
                    size: 18,
                    color: Color(0xFF757575),
                  ),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Text(
                      '${item.quantity} ${item.unit} (ID ${item.rawMaterialId})',
                    ),
                  ),
                ],
              ),
            ),
          ),
        ],
        if (mediaItems.any((item) => item.isVideo)) ...[
          const SizedBox(height: 12),
          const Text('Midias', style: TextStyle(fontWeight: FontWeight.bold)),
          const SizedBox(height: 6),
          ...mediaItems
              .where((item) => item.isVideo)
              .map(
                (item) => Padding(
                  padding: const EdgeInsets.only(bottom: 6),
                  child: Row(
                    children: [
                      const Icon(Icons.play_circle, color: Color(0xFFDA291C)),
                      const SizedBox(width: 8),
                      Expanded(child: Text(item.url)),
                    ],
                  ),
                ),
              ),
        ],
        const SizedBox(height: 16),
        Row(
          children: [
            Expanded(
              child: PrimaryButton(
                onPressed: () {
                  final error = context.read<AppState>().addToCart(product);
                  if (error != null) {
                    showMessage(context, error);
                    return;
                  }
                  Navigator.of(context).pop();
                },
                label: 'Adicionar ao carrinho',
              ),
            ),
          ],
        ),
      ],
    );
  }
}

class _MetaChip extends StatelessWidget {
  const _MetaChip({required this.label});

  final String label;

  @override
  Widget build(BuildContext context) {
    return Chip(
      label: Text(label),
      padding: const EdgeInsets.symmetric(horizontal: 8),
      backgroundColor: const Color(0xFFF5F5F5),
    );
  }
}

class _MediaItem {
  const _MediaItem._(this.url, this.type);

  final String url;
  final _MediaType type;

  bool get isVideo => type == _MediaType.video;

  static _MediaItem image(String url) => _MediaItem._(url, _MediaType.image);
  static _MediaItem video(String url) => _MediaItem._(url, _MediaType.video);
  static _MediaItem placeholder() =>
      const _MediaItem._('', _MediaType.placeholder);
}

enum _MediaType { image, video, placeholder }

class _ProductMediaCarousel extends StatefulWidget {
  const _ProductMediaCarousel({required this.items});

  final List<_MediaItem> items;

  @override
  State<_ProductMediaCarousel> createState() => _ProductMediaCarouselState();
}

class _ProductMediaCarouselState extends State<_ProductMediaCarousel> {
  late final PageController _controller;
  int _index = 0;

  @override
  void initState() {
    super.initState();
    _controller = PageController();
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Container(
          height: 260,
          decoration: BoxDecoration(
            color: const Color(0xFFF5F5F5),
            borderRadius: BorderRadius.circular(16),
          ),
          child: ClipRRect(
            borderRadius: BorderRadius.circular(16),
            child: PageView.builder(
              controller: _controller,
              itemCount: widget.items.length,
              onPageChanged: (value) => setState(() => _index = value),
              itemBuilder: (context, index) {
                final item = widget.items[index];
                if (item.type == _MediaType.placeholder) {
                  return const Center(
                    child: Icon(
                      Icons.storefront,
                      size: 72,
                      color: Colors.black26,
                    ),
                  );
                }
                if (item.isVideo) {
                  return _VideoPlaceholder(url: item.url);
                }
                return Image.network(
                  item.url,
                  fit: BoxFit.cover,
                  errorBuilder: (_, __, ___) => const Center(
                    child: Icon(
                      Icons.broken_image,
                      size: 64,
                      color: Colors.black26,
                    ),
                  ),
                );
              },
            ),
          ),
        ),
        if (widget.items.length > 1) ...[
          const SizedBox(height: 12),
          Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: List.generate(
              widget.items.length,
              (index) => AnimatedContainer(
                duration: const Duration(milliseconds: 200),
                margin: const EdgeInsets.symmetric(horizontal: 4),
                height: 6,
                width: _index == index ? 18 : 6,
                decoration: BoxDecoration(
                  color: _index == index
                      ? const Color(0xFFDA291C)
                      : const Color(0xFFBDBDBD),
                  borderRadius: BorderRadius.circular(4),
                ),
              ),
            ),
          ),
        ],
      ],
    );
  }
}

class _VideoPlaceholder extends StatelessWidget {
  const _VideoPlaceholder({required this.url});

  final String url;

  String? _youtubeId(String url) {
    final uri = Uri.tryParse(url);
    if (uri == null) {
      return null;
    }
    if (uri.host.contains('youtu.be')) {
      return uri.pathSegments.isNotEmpty ? uri.pathSegments.last : null;
    }
    if (uri.host.contains('youtube.com')) {
      return uri.queryParameters['v'];
    }
    return null;
  }

  @override
  Widget build(BuildContext context) {
    final id = _youtubeId(url);
    final thumb = id == null ? null : 'https://img.youtube.com/vi/$id/0.jpg';
    return Container(
      color: const Color(0xFFEDEDED),
      child: Stack(
        fit: StackFit.expand,
        children: [
          if (thumb != null)
            Image.network(
              thumb,
              fit: BoxFit.cover,
              errorBuilder: (_, __, ___) => const SizedBox.shrink(),
            ),
          Container(color: Colors.black.withValues(alpha: 0.2)),
          Center(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                const Icon(
                  Icons.play_circle_fill,
                  size: 64,
                  color: Colors.white,
                ),
                const SizedBox(height: 8),
                Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 16),
                  child: Text(
                    url,
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                    textAlign: TextAlign.center,
                    style: const TextStyle(color: Colors.white),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
