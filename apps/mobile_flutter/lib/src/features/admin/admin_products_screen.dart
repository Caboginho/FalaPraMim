import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'package:falapramim/src/core/api_client.dart';
import 'package:falapramim/src/core/app_state.dart';
import 'package:falapramim/src/core/ui_components.dart';
import 'package:falapramim/src/core/ui_helpers.dart';
import 'package:falapramim/src/features/admin/seller_gate.dart';
import 'package:falapramim/src/models/product.dart';
import 'package:falapramim/src/models/raw_material.dart';

class AdminProductsScreen extends StatefulWidget {
  const AdminProductsScreen({super.key});

  @override
  State<AdminProductsScreen> createState() => _AdminProductsScreenState();
}

class _AdminProductsScreenState extends State<AdminProductsScreen>
    with SellerGateMixin {
  Future<List<Product>>? _future;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _future ??= _loadProducts();
  }

  Future<List<Product>> _loadProducts() {
    return context.read<AppState>().productRepository.getMyProducts();
  }

  Future<void> _refresh() async {
    setState(() {
      _future = _loadProducts();
    });
    await _future;
  }

  @override
  Widget build(BuildContext context) {
    // Cadastro de produtos/servicos com insumos e tarefas do cronograma.
    return Scaffold(
      floatingActionButton: FloatingActionButton(
        onPressed: () => _openEditor(),
        tooltip: 'Adicionar oferta',
        child: const Icon(Icons.add),
      ),
      body: FutureBuilder<List<Product>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError) {
            if (context.watch<AppState>().isBusinessManager) {
              return Center(
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const Text('Não foi possível carregar as ofertas.'),
                    TextButton(
                      onPressed: _refresh,
                      child: const Text('Tentar novamente'),
                    ),
                  ],
                ),
              );
            }
            return SellerRequiredView(
              message:
                  'Crie ou selecione um negócio para anunciar produtos e serviços.',
              onPressed: _handleSellerCta,
            );
          }
          final products = snapshot.data ?? [];
          if (products.isEmpty) {
            return const Center(
              child: Padding(
                padding: EdgeInsets.all(24),
                child: Text(
                  'Nenhuma oferta cadastrada. Toque em + para adicionar um produto ou serviço e definir o preço.',
                  textAlign: TextAlign.center,
                ),
              ),
            );
          }
          return RefreshIndicator(
            onRefresh: _refresh,
            child: ListView.separated(
              padding: const EdgeInsets.all(16),
              itemBuilder: (context, index) {
                final product = products[index];
                final priceBasis = product.kind == 'service'
                    ? 'por atendimento'
                    : 'por unidade';
                final details = <String>[
                  product.kind == 'service' ? 'Serviço' : 'Produto',
                  if (product.category != null && product.category!.isNotEmpty)
                    product.category!,
                  if (product.kind == 'service' &&
                      product.durationMinutes != null)
                    '${product.durationMinutes} min'
                  else if (product.kind == 'product')
                    'estoque ${product.stockQty}',
                ].join(' · ');
                return Card(
                  child: ListTile(
                    title: Text(product.name),
                    subtitle: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Text(
                          '${formatCurrency(product.priceCents, currency: product.currency)} $priceBasis',
                          style: Theme.of(context).textTheme.titleSmall
                              ?.copyWith(fontWeight: FontWeight.w600),
                        ),
                        Text(
                          details,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                        ),
                      ],
                    ),
                    trailing: Wrap(
                      spacing: 8,
                      children: [
                        Icon(
                          product.isActive
                              ? Icons.check_circle
                              : Icons.pause_circle,
                          color: product.isActive
                              ? Colors.green
                              : Colors.orange,
                        ),
                        IconButton(
                          icon: const Icon(Icons.edit),
                          onPressed: () => _openEditor(product: product),
                        ),
                        IconButton(
                          icon: const Icon(Icons.delete),
                          onPressed: () => _confirmDelete(product),
                        ),
                      ],
                    ),
                  ),
                );
              },
              separatorBuilder: (_, __) => const SizedBox(height: 12),
              itemCount: products.length,
            ),
          );
        },
      ),
    );
  }

  Future<void> _openEditor({Product? product}) async {
    if (product == null) {
      final allowed = await ensureSellerProfile();
      if (!allowed) {
        return;
      }
      if (!mounted) return;
    }
    final appState = context.read<AppState>();
    final materials = await appState.rawMaterialRepository.list();
    if (!mounted) return;
    final currency =
        product?.currency ?? appState.activeBusiness?.defaultCurrency ?? 'BRL';
    final result = await showDialog<_ProductFormResult>(
      context: context,
      builder: (context) => ProductEditorDialog(
        product: product,
        materials: materials,
        currency: currency,
      ),
    );
    if (!mounted) return;
    if (result == null) {
      return;
    }
    try {
      final repo = context.read<AppState>().productRepository;
      if (product == null) {
        await repo.createProduct(
          kind: result.kind,
          name: result.name,
          priceCents: result.priceCents,
          durationMinutes: result.durationMinutes,
          isActive: result.isActive,
          category: result.category,
          featured: result.featured,
          stockQty: result.stockQty,
          minStockQty: result.minStockQty,
          workflowTemplate: result.workflowTemplate,
          imageUrls: result.imageUrls,
          videoUrls: result.videoUrls,
          ingredients: result.ingredients,
        );
      } else {
        await repo.updateProduct(
          id: product.id,
          kind: result.kind,
          name: result.name,
          priceCents: result.priceCents,
          durationMinutes: result.durationMinutes,
          isActive: result.isActive,
          category: result.category,
          featured: result.featured,
          stockQty: result.stockQty,
          minStockQty: result.minStockQty,
          workflowTemplate: result.workflowTemplate,
          imageUrls: result.imageUrls,
          videoUrls: result.videoUrls,
          ingredients: result.ingredients,
        );
      }
      if (!mounted) return;
      context.read<AppState>().bumpProducts();
      await _refresh();
    } on ApiException catch (error) {
      if (!mounted) return;
      _showMessage(error.message);
    } catch (_) {
      if (!mounted) return;
      _showMessage('Erro ao salvar produto.');
    }
  }

  Future<void> _confirmDelete(Product product) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Excluir produto'),
        content: Text('Tem certeza que deseja excluir "${product.name}"?'),
        actions: [
          TertiaryButton(
            onPressed: () => Navigator.of(context).pop(false),
            child: const Text('Cancelar'),
          ),
          PrimaryButton(
            onPressed: () => Navigator.of(context).pop(true),
            child: const Text('Excluir'),
          ),
        ],
      ),
    );
    if (!mounted) return;
    if (confirmed != true) {
      return;
    }
    try {
      await context.read<AppState>().productRepository.deleteProduct(
        product.id,
      );
      if (!mounted) return;
      context.read<AppState>().bumpProducts();
      await _refresh();
    } on ApiException catch (error) {
      if (!mounted) return;
      _showMessage(error.message);
    } catch (_) {
      if (!mounted) return;
      _showMessage('Erro ao excluir produto.');
    }
  }

  void _showMessage(String message) => showMessage(context, message);

  Future<void> _handleSellerCta() async {
    final allowed = await ensureSellerProfile();
    if (allowed) {
      await _refresh();
    }
  }
}

class ProductEditorDialog extends StatefulWidget {
  const ProductEditorDialog({
    super.key,
    this.product,
    required this.materials,
    required this.currency,
  });

  final Product? product;
  final List<RawMaterial> materials;
  final String currency;

  @override
  State<ProductEditorDialog> createState() => _ProductEditorDialogState();
}

class _ProductEditorDialogState extends State<ProductEditorDialog> {
  late final TextEditingController _nameController;
  late final TextEditingController _priceController;
  late final TextEditingController _durationController;
  late final TextEditingController _categoryController;
  late final TextEditingController _stockController;
  late final TextEditingController _minStockController;
  final TextEditingController _imagesController = TextEditingController();
  final TextEditingController _videosController = TextEditingController();
  String _kind = 'product';
  bool _isActive = true;
  bool _featured = false;
  late final List<_TaskSpec> _tasks;
  late final List<_IngredientSpec> _ingredients;

  @override
  void initState() {
    super.initState();
    _nameController = TextEditingController(text: widget.product?.name ?? '');
    _priceController = TextEditingController(
      text: widget.product != null
          ? (widget.product!.priceCents / 100)
                .toStringAsFixed(2)
                .replaceAll('.', ',')
          : '',
    );
    _durationController = TextEditingController(
      text: '${widget.product?.durationMinutes ?? 60}',
    );
    _categoryController = TextEditingController(
      text: widget.product?.category ?? '',
    );
    _stockController = TextEditingController(
      text: widget.product != null ? '${widget.product!.stockQty}' : '0',
    );
    _minStockController = TextEditingController(
      text: widget.product != null ? '${widget.product!.minStockQty}' : '0',
    );
    _kind = widget.product?.kind ?? 'product';
    _isActive = widget.product?.isActive ?? true;
    _featured = widget.product?.featured ?? false;
    _tasks = _buildInitialTasks(widget.product);
    _ingredients = _buildInitialIngredients(widget.product);
    _imagesController.text = widget.product?.imageUrls.join(', ') ?? '';
    _videosController.text = widget.product?.videoUrls.join(', ') ?? '';
  }

  @override
  void dispose() {
    _nameController.dispose();
    _priceController.dispose();
    _durationController.dispose();
    _categoryController.dispose();
    _stockController.dispose();
    _minStockController.dispose();
    _imagesController.dispose();
    _videosController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final isEditing = widget.product != null;
    return AlertDialog(
      title: Text(isEditing ? 'Editar oferta' : 'Nova oferta'),
      content: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            AppTextField(
              controller: _nameController,
              decoration: const InputDecoration(labelText: 'Nome da oferta'),
            ),
            const SizedBox(height: 12),
            AppDropdownField<String>(
              value: _kind,
              decoration: const InputDecoration(labelText: 'Tipo de oferta'),
              items: const [
                DropdownMenuItem(value: 'product', child: Text('Produto')),
                DropdownMenuItem(value: 'service', child: Text('Serviço')),
              ],
              onChanged: (value) => setState(() => _kind = value ?? 'product'),
            ),
            const SizedBox(height: 12),
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: Theme.of(context).colorScheme.surfaceContainerLow,
                borderRadius: BorderRadius.circular(12),
              ),
              child: AppTextField(
                controller: _priceController,
                keyboardType: const TextInputType.numberWithOptions(
                  decimal: true,
                ),
                decoration: InputDecoration(
                  labelText: 'Preço *',
                  prefixText: '${_currencyPrefix()} ',
                  hintText: '0,00',
                  helperText: _kind == 'service'
                      ? 'Valor total por atendimento; não é preço por hora.'
                      : 'Valor cobrado por unidade do produto.',
                ),
              ),
            ),
            const SizedBox(height: 12),
            AppTextField(
              controller: _categoryController,
              decoration: const InputDecoration(
                labelText: 'Categoria (opcional)',
              ),
            ),
            if (_kind == 'product') ...[
              const SizedBox(height: 12),
              Row(
                children: [
                  Expanded(
                    child: AppTextField(
                      controller: _stockController,
                      keyboardType: TextInputType.number,
                      decoration: const InputDecoration(
                        labelText: 'Estoque atual',
                      ),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: AppTextField(
                      controller: _minStockController,
                      keyboardType: TextInputType.number,
                      decoration: const InputDecoration(
                        labelText: 'Alerta de estoque',
                      ),
                    ),
                  ),
                ],
              ),
            ],
            if (_kind == 'service') ...[
              const SizedBox(height: 12),
              AppTextField(
                controller: _durationController,
                keyboardType: TextInputType.number,
                decoration: const InputDecoration(
                  labelText: 'Duração do atendimento',
                  suffixText: 'min',
                  helperText: 'Entre 15 e 480 minutos, em intervalos de 15.',
                ),
              ),
            ],
            SwitchListTile(
              contentPadding: EdgeInsets.zero,
              value: _isActive,
              title: const Text('Oferta ativa'),
              onChanged: (value) => setState(() => _isActive = value),
            ),
            SwitchListTile(
              contentPadding: EdgeInsets.zero,
              value: _featured,
              title: const Text('Mostrar em destaque'),
              onChanged: (value) => setState(() => _featured = value),
            ),
            ExpansionTile(
              tilePadding: EdgeInsets.zero,
              childrenPadding: const EdgeInsets.only(bottom: 8),
              title: const Text('Mais detalhes (opcional)'),
              subtitle: const Text('Fotos, insumos e etapas'),
              children: [
                AppTextField(
                  controller: _imagesController,
                  decoration: const InputDecoration(
                    labelText: 'URLs das imagens, separadas por vírgula',
                  ),
                ),
                const SizedBox(height: 8),
                AppTextField(
                  controller: _videosController,
                  decoration: const InputDecoration(
                    labelText: 'URLs dos vídeos, separadas por vírgula',
                  ),
                ),
                if (_kind == 'product') ...[
                  const SizedBox(height: 12),
                  const Align(
                    alignment: Alignment.centerLeft,
                    child: Text(
                      'Insumos (opcional)',
                      style: TextStyle(fontWeight: FontWeight.bold),
                    ),
                  ),
                  const SizedBox(height: 8),
                  if (widget.materials.isEmpty)
                    const Align(
                      alignment: Alignment.centerLeft,
                      child: Text(
                        'Cadastre matéria-prima para controlar o custo de produção.',
                      ),
                    )
                  else
                    Column(
                      children: _ingredients
                          .asMap()
                          .entries
                          .map(
                            (entry) =>
                                _buildIngredientRow(entry.key, entry.value),
                          )
                          .toList(),
                    ),
                  if (widget.materials.isNotEmpty)
                    TertiaryButton(
                      onPressed: _addIngredient,
                      icon: Icons.add,
                      child: const Text('Adicionar insumo'),
                    ),
                ],
                const SizedBox(height: 12),
                const Align(
                  alignment: Alignment.centerLeft,
                  child: Text(
                    'Etapas do pedido (opcional)',
                    style: TextStyle(fontWeight: FontWeight.bold),
                  ),
                ),
                const SizedBox(height: 8),
                Column(
                  children: _tasks
                      .asMap()
                      .entries
                      .map((entry) => _buildTaskRow(entry.key, entry.value))
                      .toList(),
                ),
                TertiaryButton(
                  onPressed: _addTask,
                  icon: Icons.add,
                  child: const Text('Adicionar etapa'),
                ),
              ],
            ),
          ],
        ),
      ),
      actions: [
        TertiaryButton(
          onPressed: () => Navigator.of(context).pop(),
          child: const Text('Cancelar'),
        ),
        PrimaryButton(onPressed: _submit, child: const Text('Salvar')),
      ],
    );
  }

  String _currencyPrefix() {
    switch (widget.currency.toUpperCase()) {
      case 'BRL':
        return r'R$';
      case 'USD':
        return r'US$';
      case 'EUR':
        return '€';
      case 'GBP':
        return '£';
      default:
        return widget.currency.toUpperCase();
    }
  }

  void _submit() {
    final name = _nameController.text.trim();
    final priceCents = parseCurrencyInputToCents(_priceController.text);
    final stockValue = int.tryParse(_stockController.text.trim()) ?? 0;
    final minStockValue = int.tryParse(_minStockController.text.trim()) ?? 0;
    final durationValue = _kind == 'service'
        ? int.tryParse(_durationController.text.trim())
        : null;
    if (name.isEmpty) {
      showMessage(context, 'Informe o nome da oferta.');
      return;
    }
    if (priceCents == null || priceCents <= 0) {
      showMessage(context, 'Informe um preço maior que zero. Ex.: 19,90.');
      return;
    }
    if (_kind == 'service' &&
        (durationValue == null ||
            durationValue < 15 ||
            durationValue > 480 ||
            durationValue % 15 != 0)) {
      showMessage(
        context,
        'Use uma duração entre 15 e 480 minutos, múltipla de 15.',
      );
      return;
    }
    final workflowTemplate = _tasks
        .where((task) => task.title.trim().isNotEmpty)
        .map(
          (task) => {
            'title': task.title.trim(),
            'stage': task.stage,
            if (task.offsetValue != null) 'due_offset_value': task.offsetValue,
            if (task.offsetUnit != null) 'due_offset_unit': task.offsetUnit,
          },
        )
        .toList();
    final imageUrls = _imagesController.text
        .split(',')
        .map((item) => item.trim())
        .where((item) => item.isNotEmpty)
        .toList();
    final videoUrls = _videosController.text
        .split(',')
        .map((item) => item.trim())
        .where((item) => item.isNotEmpty)
        .toList();
    final ingredients = _ingredients
        .where((item) => item.rawMaterialId.isNotEmpty)
        .map(
          (item) => {
            'raw_material_id': item.rawMaterialId,
            'quantity': item.quantity,
            'unit': item.unit,
          },
        )
        .toList();
    final result = _ProductFormResult(
      name: name,
      priceCents: priceCents,
      durationMinutes: durationValue,
      category: _categoryController.text.trim().isEmpty
          ? null
          : _categoryController.text.trim(),
      kind: _kind,
      isActive: _isActive,
      featured: _featured,
      stockQty: stockValue,
      minStockQty: minStockValue,
      workflowTemplate: workflowTemplate,
      imageUrls: imageUrls,
      videoUrls: videoUrls,
      ingredients: ingredients,
    );
    Navigator.of(context).pop(result);
  }

  List<_TaskSpec> _buildInitialTasks(Product? product) {
    if (product == null || product.defaultWorkflowTemplate.isEmpty) {
      return [
        _TaskSpec(title: 'Producao', stage: 10),
        _TaskSpec(title: 'Embalagem', stage: 20),
        _TaskSpec(title: 'Entrega/Retirada', stage: 30),
      ];
    }
    return product.defaultWorkflowTemplate
        .map(
          (item) => _TaskSpec(
            title: (item['title'] ?? '').toString(),
            stage: (item['stage'] is int) ? item['stage'] as int : 20,
            offsetValue:
                item['due_offset_value'] as int? ??
                item['due_days_offset'] as int?,
            offsetUnit:
                item['due_offset_unit'] as String? ??
                (item['due_days_offset'] != null ? 'days' : null),
          ),
        )
        .toList();
  }

  List<_IngredientSpec> _buildInitialIngredients(Product? product) {
    if (product == null || product.ingredients.isEmpty) {
      return [];
    }
    return product.ingredients
        .map(
          (item) => _IngredientSpec(
            rawMaterialId: item.rawMaterialId,
            quantity: item.quantity,
            unit: item.unit,
          ),
        )
        .toList();
  }

  Widget _buildIngredientRow(int index, _IngredientSpec ingredient) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          AppDropdownField<String>(
            value: ingredient.rawMaterialId,
            isExpanded: true,
            decoration: const InputDecoration(labelText: 'Matéria-prima'),
            items: widget.materials
                .map(
                  (material) => DropdownMenuItem(
                    value: material.id,
                    child: Text(material.name),
                  ),
                )
                .toList(),
            onChanged: (value) => setState(() {
              ingredient.rawMaterialId = value ?? ingredient.rawMaterialId;
              final material = widget.materials.firstWhere(
                (item) => item.id == ingredient.rawMaterialId,
              );
              if (ingredient.unit.isEmpty) {
                ingredient.unit = material.unit;
              }
            }),
          ),
          Row(
            children: [
              SizedBox(
                width: 88,
                child: AppTextFormField(
                  initialValue: ingredient.quantity.toString(),
                  decoration: const InputDecoration(labelText: 'Quantidade'),
                  keyboardType: TextInputType.number,
                  onChanged: (value) {
                    ingredient.quantity =
                        int.tryParse(value) ?? ingredient.quantity;
                  },
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: AppTextFormField(
                  initialValue: ingredient.unit,
                  decoration: const InputDecoration(labelText: 'Unidade'),
                  onChanged: (value) => ingredient.unit = value,
                ),
              ),
              IconButton(
                onPressed: () => _removeIngredient(index),
                icon: const Icon(Icons.delete, color: Color(0xFFF44336)),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildTaskRow(int index, _TaskSpec task) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 8),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          AppTextFormField(
            initialValue: task.title,
            decoration: const InputDecoration(labelText: 'Etapa'),
            onChanged: (value) => task.title = value,
          ),
          Row(
            children: [
              Expanded(
                flex: 3,
                child: AppDropdownField<int>(
                  value: task.stage,
                  decoration: const InputDecoration(labelText: 'Fase'),
                  items: const [
                    DropdownMenuItem(value: 10, child: Text('Produção')),
                    DropdownMenuItem(value: 20, child: Text('Preparação')),
                    DropdownMenuItem(value: 30, child: Text('Entrega')),
                  ],
                  onChanged: (value) =>
                      setState(() => task.stage = value ?? 20),
                ),
              ),
              const SizedBox(width: 8),
              SizedBox(
                width: 72,
                child: AppTextFormField(
                  initialValue: task.offsetValue != null
                      ? '${task.offsetValue}'
                      : '',
                  decoration: const InputDecoration(labelText: 'Prazo'),
                  keyboardType: TextInputType.number,
                  onChanged: (value) {
                    task.offsetValue = int.tryParse(value);
                  },
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                flex: 2,
                child: AppDropdownField<String>(
                  value: task.offsetUnit,
                  decoration: const InputDecoration(labelText: 'Unidade'),
                  items: const [
                    DropdownMenuItem(value: 'minutes', child: Text('Min')),
                    DropdownMenuItem(value: 'hours', child: Text('Horas')),
                    DropdownMenuItem(value: 'days', child: Text('Dias')),
                    DropdownMenuItem(value: 'months', child: Text('Meses')),
                  ],
                  onChanged: (value) => setState(() => task.offsetUnit = value),
                ),
              ),
              IconButton(
                onPressed: () => _removeTask(index),
                icon: const Icon(Icons.delete, color: Color(0xFFF44336)),
              ),
            ],
          ),
        ],
      ),
    );
  }

  void _addTask() {
    setState(() {
      _tasks.add(_TaskSpec(title: '', stage: 20));
    });
  }

  void _removeTask(int index) {
    if (_tasks.length <= 1) {
      return;
    }
    setState(() {
      _tasks.removeAt(index);
    });
  }

  void _addIngredient() {
    if (widget.materials.isEmpty) {
      return;
    }
    final material = widget.materials.first;
    setState(() {
      _ingredients.add(
        _IngredientSpec(
          rawMaterialId: material.id,
          quantity: 1,
          unit: material.unit,
        ),
      );
    });
  }

  void _removeIngredient(int index) {
    setState(() {
      _ingredients.removeAt(index);
    });
  }
}

class _ProductFormResult {
  _ProductFormResult({
    required this.name,
    required this.priceCents,
    required this.durationMinutes,
    required this.category,
    required this.kind,
    required this.isActive,
    required this.featured,
    required this.stockQty,
    required this.minStockQty,
    required this.workflowTemplate,
    required this.imageUrls,
    required this.videoUrls,
    required this.ingredients,
  });

  final String name;
  final int priceCents;
  final int? durationMinutes;
  final String? category;
  final String kind;
  final bool isActive;
  final bool featured;
  final int stockQty;
  final int minStockQty;
  final List<Map<String, dynamic>> workflowTemplate;
  final List<String> imageUrls;
  final List<String> videoUrls;
  final List<Map<String, dynamic>> ingredients;
}

class _TaskSpec {
  _TaskSpec({
    required this.title,
    required this.stage,
    this.offsetValue,
    this.offsetUnit,
  });

  String title;
  int stage;
  int? offsetValue;
  String? offsetUnit;
}

class _IngredientSpec {
  _IngredientSpec({
    required this.rawMaterialId,
    required this.quantity,
    required this.unit,
  });

  String rawMaterialId;
  int quantity;
  String unit;
}
