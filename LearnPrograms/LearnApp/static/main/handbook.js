(function () {
    const BOOKS = {
        python: [
            ["Ввод и вывод", [
                ["input()", "строка из stdin", "s = input()"],
                ["int(input())", "одно целое число", "n = int(input())"],
                ["map(int, split())", "числа из строки", "a = list(map(int, input().split()))"],
                ["print(...)", "вывод через пробел", "print(*a)"],
                ["sep / end", "разделитель и конец строки", "print(a, b, sep=' ', end='\\n')"],
                ["f-строка", "подстановка значений", "print(f\"{n} {s}\")"],
            ]],
            ["Строки", [
                ["split()", "разбить по пробелам", "parts = s.split()"],
                ["join()", "склеить список строк", "text = ' '.join(parts)"],
                ["strip()", "убрать пробелы по краям", "s = s.strip()"],
                ["replace()", "заменить подстроку", "s = s.replace(old, new)"],
                ["find()", "индекс или -1", "i = s.find(sub)"],
                ["count()", "сколько вхождений", "s.count(sub)"],
                ["lower() / upper()", "регистр", "s = s.lower()"],
                ["startswith()", "префикс", "s.startswith(prefix)"],
                ["endswith()", "суффикс", "s.endswith(suffix)"],
                ["срез / разворот", "s[a:b], разворот", "rev = s[::-1]"],
            ]],
            ["Списки", [
                ["append()", "добавить в конец", "a.append(x)"],
                ["pop()", "снять последний", "x = a.pop()"],
                ["insert()", "вставить по индексу", "a.insert(i, x)"],
                ["sort()", "сортировка на месте", "a.sort()"],
                ["sorted()", "новый отсортированный", "b = sorted(a)"],
                ["reverse()", "развернуть на месте", "a.reverse()"],
                ["len / sum", "длина и сумма", "n, total = len(a), sum(a)"],
                ["min / max", "крайние значения", "lo, hi = min(a), max(a)"],
                ["count()", "сколько раз встречается", "a.count(x)"],
                ["список из n нулей", "заранее заданный размер", "a = [0] * n"],
            ]],
            ["Словари и множества", [
                ["dict.get()", "значение или запасное", "v = d.get(key, 0)"],
                ["items()", "пары ключ-значение", "for k, v in d.items():\n    pass"],
                ["счётчик", "частота ключа", "d[x] = d.get(x, 0) + 1"],
                ["set()", "множество", "seen = set()"],
                ["add()", "добавить элемент", "seen.add(x)"],
                ["in", "проверка вхождения", "if x in seen:\n    pass"],
                ["discard()", "удалить, если есть", "seen.discard(x)"],
            ]],
            ["Математика", [
                ["abs()", "модуль", "abs(x)"],
                ["pow()", "степень, можно по модулю", "pow(a, b, mod)"],
                ["divmod()", "частное и остаток", "q, r = divmod(a, b)"],
                ["math.gcd()", "НОД", "import math\nmath.gcd(a, b)"],
                ["math.isqrt()", "целый корень", "import math\nmath.isqrt(n)"],
                ["math.sqrt()", "вещественный корень", "import math\nmath.sqrt(x)"],
                ["ceil / floor", "округление", "import math\nmath.ceil(x)\nmath.floor(x)"],
            ]],
            ["Перебор", [
                ["range()", "диапазон индексов", "for i in range(n):\n    pass"],
                ["enumerate()", "индекс и элемент", "for i, x in enumerate(a):\n    pass"],
                ["zip()", "несколько списков сразу", "for x, y in zip(a, b):\n    pass"],
                ["any()", "хотя бы одно истинно", "any(x > 0 for x in a)"],
                ["all()", "все истинны", "all(x > 0 for x in a)"],
                ["sorted + key", "сортировка по правилу", "a.sort(key=lambda x: -x)"],
            ]],
            ["Куча, очередь, поиск", [
                ["Counter", "частоты", "from collections import Counter\ncnt = Counter(a)"],
                ["deque", "очередь с двух концов", "from collections import deque\nq = deque()\nq.append(x)\nq.popleft()"],
                ["heappush / heappop", "мин-куча", "import heapq\nheapq.heappush(h, x)\nx = heapq.heappop(h)"],
                ["bisect_left", "позиция вставки", "import bisect\ni = bisect.bisect_left(a, x)"],
                ["bisect_right", "после равных", "import bisect\ni = bisect.bisect_right(a, x)"],
                ["heapify", "сделать кучу из списка", "import heapq\nheapq.heapify(h)"],
                ["nlargest / nsmallest", "k крайних", "import heapq\nheapq.nlargest(k, a)\nheapq.nsmallest(k, a)"],
                ["defaultdict", "значение по умолчанию", "from collections import defaultdict\nd = defaultdict(int)\nd[x] += 1"],
                ["most_common", "частые элементы", "from collections import Counter\nCounter(a).most_common(3)"],
            ]],
            ["Строки ещё", [
                ["isdigit()", "только цифры", "s.isdigit()"],
                ["isalpha()", "только буквы", "s.isalpha()"],
                ["isalnum()", "буквы и цифры", "s.isalnum()"],
                ["splitlines()", "по строкам", "lines = text.splitlines()"],
                ["partition()", "до и после разделителя", "left, sep, right = s.partition(':')"],
                ["zfill()", "дополнить нулями", "s.zfill(width)"],
                ["ljust / rjust / center", "выравнивание", "s.ljust(width)\ns.rjust(width)\ns.center(width)"],
                ["removeprefix()", "убрать начало", "s.removeprefix(prefix)"],
                ["removesuffix()", "убрать конец", "s.removesuffix(suffix)"],
                ["capitalize / title", "заглавные", "s.capitalize()\ns.title()"],
                ["swapcase()", "сменить регистр", "s.swapcase()"],
                ["isupper / islower", "проверка регистра", "s.isupper()\ns.islower()"],
            ]],
            ["Списки ещё", [
                ["extend()", "добавить несколько", "a.extend(other)"],
                ["remove()", "удалить первое значение", "a.remove(x)"],
                ["index()", "индекс или ошибка", "i = a.index(x)"],
                ["clear()", "очистить", "a.clear()"],
                ["copy()", "неглубокая копия", "b = a.copy()"],
                ["del", "удалить по индексу или срезу", "del a[i]\ndel a[l:r]"],
                ["срез", "кусок и шаг", "a[l:r]\na[::2]\na[::-1]"],
                ["список списков", "n строк по m", "grid = [[0] * m for _ in range(n)]"],
                ["comprehension", "собрать по правилу", "b = [x * x for x in a if x > 0]"],
            ]],
            ["Словари и множества ещё", [
                ["keys / values", "ключи и значения", "d.keys()\nd.values()"],
                ["pop()", "забрать и удалить", "v = d.pop(key, None)"],
                ["setdefault()", "записать, если нет", "d.setdefault(key, []).append(x)"],
                ["update()", "дописать пары", "d.update(other)"],
                ["union |", "объединение множеств", "both = a | b"],
                ["intersection &", "пересечение", "common = a & b"],
                ["difference -", "разность", "only = a - b"],
                ["^", "симметрическая разность", "diff = a ^ b"],
                ["remove()", "удалить или ошибка", "seen.remove(x)"],
            ]],
            ["Математика ещё", [
                ["round()", "округление", "round(x)\nround(x, 2)"],
                ["math.factorial()", "факториал", "import math\nmath.factorial(n)"],
                ["math.lcm()", "НОК", "import math\nmath.lcm(a, b)"],
                ["math.comb()", "сочетания C(n, k)", "import math\nmath.comb(n, k)"],
                ["math.perm()", "размещения", "import math\nmath.perm(n, k)"],
                ["log / log2 / log10", "логарифмы", "import math\nmath.log(x)\nmath.log2(x)\nmath.log10(x)"],
                ["pi / e / inf", "константы", "import math\nmath.pi\nmath.e\nmath.inf"],
                ["hypot()", "длина вектора", "import math\nmath.hypot(x, y)"],
                ["sin / cos / tan", "радианы", "import math\nmath.sin(x)\nmath.cos(x)\nmath.tan(x)"],
                ["radians / degrees", "перевод углов", "import math\nmath.radians(deg)\nmath.degrees(rad)"],
                ["floor div", "целое деление", "q = a // b"],
            ]],
            ["Биты и числа", [
                ["bin / hex / oct", "системы счисления", "bin(n)\nhex(n)\noct(n)"],
                ["int(s, base)", "строка в число", "n = int(s, 2)"],
                ["ord / chr", "код символа", "ord('a')\nchr(97)"],
                ["bit_count()", "число единичных бит", "n.bit_count()"],
                ["bit_length()", "длина в битах", "n.bit_length()"],
                ["сдвиги", "влево и вправо", "n << k\nn >> k"],
                ["маски", "бит, И, ИЛИ, XOR", "n & 1\nn | (1 << k)\nn ^ (1 << k)"],
                ["float('inf')", "бесконечность", "INF = float('inf')"],
            ]],
            ["itertools и functools", [
                ["permutations", "перестановки", "from itertools import permutations\nfor p in permutations(a):\n    pass"],
                ["combinations", "сочетания", "from itertools import combinations\nfor c in combinations(a, k):\n    pass"],
                ["product", "декартово произведение", "from itertools import product\nfor t in product(range(n), repeat=2):\n    pass"],
                ["accumulate", "префиксные суммы", "from itertools import accumulate\npref = list(accumulate(a))"],
                ["groupby", "группы подряд равных", "from itertools import groupby\nfor key, grp in groupby(a):\n    pass"],
                ["reduce", "свернуть последовательность", "from functools import reduce\nreduce(lambda x, y: x + y, a, 0)"],
                ["lru_cache", "кэш рекурсии", "from functools import lru_cache\n@lru_cache(None)\ndef f(n):\n    return n"],
            ]],
            ["Ввод целиком и прочее", [
                ["sys.stdin.read()", "весь stdin", "import sys\ndata = sys.stdin.read().split()"],
                ["readline()", "одна строка", "import sys\nline = sys.stdin.readline()"],
                ["setrecursionlimit", "глубже рекурсия", "import sys\nsys.setrecursionlimit(1_000_000)"],
                ["reversed()", "обход с конца", "for x in reversed(a):\n    pass"],
                ["map / filter", "преобразование и отбор", "list(map(int, row))\nlist(filter(None, a))"],
                ["next()", "следующий элемент", "x = next(it)"],
                ["ascii_lowercase", "английский алфавит", "import string\nstring.ascii_lowercase"],
                ["deepcopy", "полная копия", "import copy\nb = copy.deepcopy(a)"],
                ["Fraction", "дробь без потери точности", "from fractions import Fraction\nFraction(a, b)"],
            ]],
        ],
        cpp: [
            ["Ввод и вывод", [
                ["cin >>", "числа и слова", "cin >> n;"],
                ["cout <<", "вывод и перевод строки", "cout << n << \"\\n\";"],
                ["getline()", "строка целиком", "string s;\ngetline(cin, s);"],
                ["sync / tie", "ускорить iostream", "ios::sync_with_stdio(false);\ncin.tie(nullptr);"],
                ["несколько чисел", "цикл чтения", "for (int i = 0; i < n; ++i) cin >> a[i];"],
            ]],
            ["Строки", [
                ["string", "объявление", "string s;"],
                ["size()", "длина", "s.size()"],
                ["substr()", "подстрока", "s.substr(pos, len)"],
                ["find()", "индекс или npos", "auto i = s.find(sub);"],
                ["stoi / stoll", "строка в число", "int x = stoi(s);\nlong long y = stoll(s);"],
                ["to_string()", "число в строку", "string s = to_string(x);"],
                ["символ", "доступ по индексу", "char c = s[i];"],
            ]],
            ["vector", [
                ["vector", "динамический массив", "vector<int> a(n);"],
                ["push_back()", "добавить в конец", "a.push_back(x);"],
                ["pop_back()", "удалить последний", "a.pop_back();"],
                ["size()", "длина", "a.size()"],
                ["front / back", "первый и последний", "a.front();\na.back();"],
                ["сортировка по убыванию", "свой компаратор", "sort(a.begin(), a.end(), greater<int>());"],
            ]],
            ["Алгоритмы", [
                ["sort()", "по возрастанию", "sort(a.begin(), a.end());"],
                ["reverse()", "развернуть", "reverse(a.begin(), a.end());"],
                ["lower_bound()", "первый >= x", "auto it = lower_bound(a.begin(), a.end(), x);"],
                ["upper_bound()", "первый > x", "auto it = upper_bound(a.begin(), a.end(), x);"],
                ["binary_search()", "есть ли значение", "binary_search(a.begin(), a.end(), x);"],
                ["min_element()", "итератор минимума", "*min_element(a.begin(), a.end());"],
                ["max_element()", "итератор максимума", "*max_element(a.begin(), a.end());"],
                ["unique()", "сжать подряд равные", "a.erase(unique(a.begin(), a.end()), a.end());"],
                ["min / max", "два значения", "min(x, y);\nmax(x, y);"],
                ["swap()", "обмен", "swap(x, y);"],
            ]],
            ["map и set", [
                ["map", "упорядоченный словарь", "map<int, int> mp;\nmp[key] += 1;"],
                ["unordered_map", "хеш-словарь", "unordered_map<int, int> mp;"],
                ["count()", "есть ли ключ", "if (mp.count(key)) { }"],
                ["set", "уникальные упорядоченные", "set<int> st;\nst.insert(x);"],
                ["set::count", "проверка", "st.count(x);"],
                ["erase()", "удалить", "st.erase(x);"],
                ["unordered_set", "хеш-множество", "unordered_set<int> st;"],
            ]],
            ["Очередь и стек", [
                ["queue", "очередь FIFO", "queue<int> q;\nq.push(x);\nint v = q.front();\nq.pop();"],
                ["stack", "стек LIFO", "stack<int> st;\nst.push(x);\nint v = st.top();\nst.pop();"],
                ["priority_queue", "макс-куча", "priority_queue<int> pq;\npq.push(x);\npq.top();\npq.pop();"],
                ["мин-куча", "greater", "priority_queue<int, vector<int>, greater<int>> pq;"],
            ]],
            ["Математика", [
                ["abs()", "модуль", "abs(x);"],
                ["sqrt() / pow()", "корень и степень", "sqrt(x);\npow(a, b);"],
                ["std::gcd()", "НОД, C++17", "std::gcd(a, b);"],
                ["__builtin_popcount", "число единичных бит", "__builtin_popcount(x);"],
                ["__builtin_popcountll", "для long long", "__builtin_popcountll(x);"],
                ["остаток", "a % b, следить за знаком", "int r = a % b;\nif (r < 0) r += b;"],
                ["std::lcm()", "НОК, C++17", "std::lcm(a, b);"],
                ["floor / ceil / round", "округление", "floor(x);\nceil(x);\nround(x);"],
                ["log / log2", "логарифмы", "log(x);\nlog2(x);"],
                ["sin / cos", "радианы", "sin(x);\ncos(x);"],
                ["LLONG_MAX", "пределы чисел", "LLONG_MAX\nINT_MAX"],
            ]],
            ["Строки ещё", [
                ["empty()", "пустая ли", "s.empty();"],
                ["push_back / pop_back", "символ в конец", "s.push_back(c);\ns.pop_back();"],
                ["append()", "дописать", "s.append(other);"],
                ["insert()", "вставить", "s.insert(pos, other);"],
                ["erase()", "вырезать", "s.erase(pos, len);"],
                ["compare()", "сравнение", "s.compare(other);"],
                ["stod()", "строка в double", "double x = stod(s);"],
                ["getline(delim)", "до разделителя", "getline(cin, s, ',');"],
            ]],
            ["vector ещё", [
                ["resize()", "изменить длину", "a.resize(n);"],
                ["assign()", "заменить содержимое", "a.assign(n, value);"],
                ["clear() / empty()", "очистить и проверить", "a.clear();\na.empty();"],
                ["insert / erase", "в середину", "a.insert(a.begin() + i, x);\na.erase(a.begin() + i);"],
                ["at()", "с проверкой границы", "a.at(i);"],
                ["2D vector", "таблица", "vector<vector<int>> g(n, vector<int>(m));"],
            ]],
            ["Алгоритмы ещё", [
                ["count()", "сколько равных", "count(a.begin(), a.end(), x);"],
                ["find()", "первый равный", "find(a.begin(), a.end(), x);"],
                ["fill()", "заполнить", "fill(a.begin(), a.end(), value);"],
                ["iota()", "0, 1, 2, ...", "iota(a.begin(), a.end(), 0);"],
                ["accumulate()", "сумма", "accumulate(a.begin(), a.end(), 0LL);"],
                ["next_permutation", "следующая перестановка", "next_permutation(a.begin(), a.end());"],
                ["minmax()", "оба сразу", "auto [lo, hi] = minmax(x, y);"],
                ["clamp()", "зажать в отрезок", "clamp(x, lo, hi);"],
                ["distance()", "между итераторами", "distance(a.begin(), it);"],
                ["sort по правилу", "лямбда", "sort(a.begin(), a.end(), [](int x, int y){ return x > y; });"],
            ]],
            ["Пары, биты, поток", [
                ["pair", "два поля", "pair<int, int> p = {a, b};\np.first;\np.second;"],
                ["tuple / tie", "несколько значений", "tuple<int, int, int> t = {a, b, c};\nauto [x, y, z] = t;"],
                ["bitset", "набор бит", "bitset<64> b(n);\nb.count();\nb.test(i);"],
                ["__builtin_ctz", "нули справа", "__builtin_ctz(x);"],
                ["__builtin_clz", "нули слева", "__builtin_clz(x);"],
                ["stringstream", "строка как поток", "stringstream ss(s);\nss >> x;"],
                ["to_string + поток", "собрать строку", "ostringstream out;\nout << a << ' ' << b;"],
                ["scanf / printf", "быстрый ввод-вывод", "scanf(\"%d\", &n);\nprintf(\"%d\\n\", n);"],
                ["deque", "с двух концов", "deque<int> dq;\ndq.push_front(x);\ndq.push_back(y);"],
                ["multiset", "повторы, упорядочен", "multiset<int> ms;\nms.insert(x);\nms.erase(ms.find(x));"],
            ]],
        ],
        java: [
            ["Ввод и вывод", [
                ["Scanner", "чтение из stdin", "Scanner sc = new Scanner(System.in);"],
                ["nextInt()", "целое", "int n = sc.nextInt();"],
                ["nextLong()", "длинное целое", "long x = sc.nextLong();"],
                ["next()", "слово до пробела", "String s = sc.next();"],
                ["nextLine()", "строка до конца", "String line = sc.nextLine();"],
                ["println()", "вывод строки", "System.out.println(x);"],
                ["printf()", "форматированный вывод", "System.out.printf(\"%d %s%n\", n, s);"],
            ]],
            ["Строки", [
                ["length()", "длина", "s.length()"],
                ["charAt()", "символ", "s.charAt(i)"],
                ["substring()", "подстрока [l, r)", "s.substring(l, r)"],
                ["indexOf()", "индекс или -1", "s.indexOf(sub)"],
                ["contains()", "есть подстрока", "s.contains(sub)"],
                ["replace()", "замена", "s.replace(oldText, repl)"],
                ["split()", "разбить", "String[] parts = s.split(\" \");"],
                ["toLowerCase()", "нижний регистр", "s.toLowerCase()"],
                ["parseInt / parseLong", "строка в число", "int x = Integer.parseInt(s);\nlong y = Long.parseLong(s);"],
                ["valueOf()", "число в строку", "String.valueOf(x)"],
                ["StringBuilder", "сборка и разворот", "StringBuilder sb = new StringBuilder();\nsb.append(x);\nsb.reverse();"],
            ]],
            ["Массивы и списки", [
                ["массив", "фиксированная длина", "int[] a = new int[n];"],
                ["Arrays.sort()", "сортировка", "Arrays.sort(a);"],
                ["Arrays.fill()", "заполнить", "Arrays.fill(a, value);"],
                ["binarySearch()", "в отсортированном", "Arrays.binarySearch(a, x);"],
                ["ArrayList", "динамический список", "ArrayList<Integer> list = new ArrayList<>();"],
                ["add / get / set", "вставка и доступ", "list.add(x);\nint v = list.get(i);\nlist.set(i, x);"],
                ["size()", "длина списка", "list.size()"],
                ["Collections.sort()", "сортировка списка", "Collections.sort(list);"],
                ["reverse()", "развернуть список", "Collections.reverse(list);"],
                ["min / max", "крайние в списке", "Collections.min(list);\nCollections.max(list);"],
            ]],
            ["Map и Set", [
                ["HashMap", "словарь", "HashMap<Integer, Integer> map = new HashMap<>();"],
                ["getOrDefault()", "значение или запасное", "map.getOrDefault(key, 0)"],
                ["put()", "записать", "map.put(key, value);"],
                ["containsKey()", "есть ключ", "map.containsKey(key)"],
                ["HashSet", "множество", "HashSet<Integer> set = new HashSet<>();"],
                ["add / contains", "добавить и проверить", "set.add(x);\nset.contains(x);"],
            ]],
            ["Математика", [
                ["Math.abs()", "модуль", "Math.abs(x)"],
                ["Math.min / max", "два числа", "Math.min(a, b);\nMath.max(a, b);"],
                ["Math.sqrt()", "корень", "Math.sqrt(x)"],
                ["Math.pow()", "степень, double", "Math.pow(a, b)"],
                ["остаток", "для отрицательных", "int r = Math.floorMod(a, b);"],
                ["floor / ceil / round", "округление", "Math.floor(x);\nMath.ceil(x);\nMath.round(x);"],
                ["log / log10", "логарифмы", "Math.log(x);\nMath.log10(x);"],
                ["sin / cos", "радианы", "Math.sin(x);\nMath.cos(x);"],
                ["PI", "число пи", "Math.PI"],
            ]],
            ["Строки ещё", [
                ["equals()", "сравнение содержимого", "s.equals(other)"],
                ["equalsIgnoreCase()", "без регистра", "s.equalsIgnoreCase(other)"],
                ["trim()", "убрать края", "s.trim()"],
                ["isEmpty()", "пустая", "s.isEmpty()"],
                ["startsWith / endsWith", "край строки", "s.startsWith(prefix);\ns.endsWith(suffix);"],
                ["compareTo()", "лексикографически", "s.compareTo(other)"],
                ["toCharArray()", "массив символов", "char[] ch = s.toCharArray();"],
                ["repeat()", "повторить", "s.repeat(n)"],
                ["format()", "сборка по шаблону", "String.format(\"%d %s\", n, s)"],
                ["isDigit / isLetter", "класс символа", "Character.isDigit(c);\nCharacter.isLetter(c);"],
            ]],
            ["Списки ещё", [
                ["remove()", "по индексу или значению", "list.remove(list.size() - 1);"],
                ["contains()", "есть элемент", "list.contains(x)"],
                ["indexOf()", "индекс или -1", "list.indexOf(x)"],
                ["isEmpty() / clear()", "пусто и очистить", "list.isEmpty();\nlist.clear();"],
                ["Arrays.copyOf()", "копия массива", "int[] b = Arrays.copyOf(a, n);"],
                ["Arrays.equals()", "сравнить массивы", "Arrays.equals(a, b)"],
                ["sort диапазона", "кусок массива", "Arrays.sort(a, l, r);"],
                ["frequency()", "сколько раз в списке", "Collections.frequency(list, x)"],
                ["binarySearch списка", "в отсортированном", "Collections.binarySearch(list, x);"],
                ["swap()", "два индекса", "Collections.swap(list, i, j);"],
            ]],
            ["Очереди и деревья", [
                ["ArrayDeque", "стек и очередь", "ArrayDeque<Integer> dq = new ArrayDeque<>();\ndq.addLast(x);\ndq.removeFirst();"],
                ["PriorityQueue", "мин-куча", "PriorityQueue<Integer> pq = new PriorityQueue<>();\npq.add(x);\npq.peek();\npq.poll();"],
                ["макс-куча", "обратный порядок", "PriorityQueue<Integer> pq = new PriorityQueue<>(Collections.reverseOrder());"],
                ["TreeSet", "упорядоченное множество", "TreeSet<Integer> set = new TreeSet<>();\nset.ceiling(x);\nset.floor(x);"],
                ["TreeMap", "упорядоченный словарь", "TreeMap<Integer, Integer> map = new TreeMap<>();"],
                ["keySet()", "ключи словаря", "map.keySet()"],
                ["remove()", "удалить ключ", "map.remove(key);"],
            ]],
            ["Числа и BigInteger", [
                ["parseInt с основанием", "двоичная и другие", "Integer.parseInt(s, 2)"],
                ["toBinaryString", "в двоичную строку", "Integer.toBinaryString(n)"],
                ["bitCount()", "единичные биты", "Integer.bitCount(n)"],
                ["numberOfLeadingZeros", "нули слева", "Integer.numberOfLeadingZeros(n)"],
                ["compare()", "сравнение чисел", "Integer.compare(a, b)"],
                ["BigInteger", "длинные числа", "BigInteger x = new BigInteger(s);\nx.add(y);\nx.mod(m);"],
                ["valueOf", "из long", "BigInteger.valueOf(n)"],
                ["gcd", "НОД больших", "x.gcd(y)"],
            ]],
            ["Быстрый ввод", [
                ["BufferedReader", "быстрее Scanner", "BufferedReader br = new BufferedReader(new InputStreamReader(System.in));\nString line = br.readLine();"],
                ["split строки", "числа из строки", "String[] p = line.split(\" \");\nint x = Integer.parseInt(p[0]);"],
                ["StringBuilder вывод", "собрать ответ", "StringBuilder out = new StringBuilder();\nout.append(x).append('\\n');\nSystem.out.print(out);"],
            ]],
        ],
        javascript: [
            ["Ввод и вывод", [
                ["readFileSync", "весь stdin в Node", "const fs = require('fs');\nconst data = fs.readFileSync(0, 'utf8').trim();"],
                ["split токенов", "числа через пробелы", "const tok = data.split(/\\s+/);\nlet p = 0;\nconst next = () => tok[p++];"],
                ["Number / parseInt", "строка в число", "const n = Number(next());"],
                ["console.log()", "вывод", "console.log(n);"],
                ["join вывода", "несколько чисел", "console.log(a.join(' '));"],
            ]],
            ["Строки", [
                ["split()", "разбить", "s.split(' ')"],
                ["trim()", "убрать края", "s.trim()"],
                ["replace()", "замена", "s.replace(oldText, repl)"],
                ["includes()", "есть подстрока", "s.includes(sub)"],
                ["indexOf()", "индекс или -1", "s.indexOf(sub)"],
                ["startsWith()", "префикс", "s.startsWith(prefix)"],
                ["endsWith()", "суффикс", "s.endsWith(suffix)"],
                ["toLowerCase()", "регистр", "s.toLowerCase()"],
                ["slice()", "подстрока", "s.slice(l, r)"],
            ]],
            ["Массивы", [
                ["push / pop", "конец массива", "a.push(x);\nconst x = a.pop();"],
                ["map(Number)", "строки в числа", "const a = line.split(' ').map(Number);"],
                ["sort чисел", "не лексикографически", "a.sort((x, y) => x - y);"],
                ["filter()", "отобрать", "a.filter((x) => x > 0);"],
                ["reduce()", "свернуть, например сумма", "a.reduce((s, x) => s + x, 0);"],
                ["includes()", "есть элемент", "a.includes(x)"],
                ["indexOf()", "индекс элемента", "a.indexOf(x)"],
                ["slice()", "копия куска", "a.slice(l, r)"],
                ["reverse()", "развернуть", "a.reverse();"],
                ["join()", "склеить в строку", "a.join(' ')"],
            ]],
            ["Math, Set, Map", [
                ["Math.abs()", "модуль", "Math.abs(x)"],
                ["Math.min / max", "несколько чисел", "Math.min(...a);\nMath.max(x, y);"],
                ["floor / ceil", "округление", "Math.floor(x);\nMath.ceil(x);"],
                ["Math.sqrt / pow", "корень и степень", "Math.sqrt(x);\nMath.pow(a, b);"],
                ["Set", "уникальные значения", "const set = new Set();\nset.add(x);\nset.has(x);"],
                ["Map", "словарь", "const map = new Map();\nmap.set(k, v);\nmap.get(k);"],
                ["Object.keys()", "ключи объекта", "Object.keys(obj)"],
                ["JSON", "разбор и сборка", "JSON.parse(text);\nJSON.stringify(obj);"],
                ["Math.round / trunc", "к целому", "Math.round(x);\nMath.trunc(x);"],
                ["Math.sign()", "знак числа", "Math.sign(x)"],
                ["Math.hypot()", "длина вектора", "Math.hypot(x, y)"],
                ["log / log2 / log10", "логарифмы", "Math.log(x);\nMath.log2(x);\nMath.log10(x);"],
                ["Math.PI", "число пи", "Math.PI"],
                ["Set delete / size", "удалить и размер", "set.delete(x);\nset.size;"],
                ["Map has / delete", "проверка и удаление", "map.has(k);\nmap.delete(k);"],
            ]],
            ["Строки ещё", [
                ["repeat()", "повторить", "s.repeat(n)"],
                ["padStart / padEnd", "дополнить до длины", "s.padStart(width, '0');\ns.padEnd(width, ' ')"],
                ["replaceAll()", "все вхождения", "s.replaceAll(oldText, repl)"],
                ["match()", "по регулярному выражению", "s.match(/\\d+/g)"],
                ["charAt / charCodeAt", "символ и его код", "s.charAt(i);\ns.charCodeAt(i);"],
                ["fromCharCode()", "символ из кода", "String.fromCharCode(code)"],
                ["startsWith код", "код символа", "'a'.charCodeAt(0)"],
                ["шаблонная строка", "подстановка", "`${n} ${s}`"],
                ["localeCompare()", "сравнение строк", "s.localeCompare(other)"],
            ]],
            ["Массивы ещё", [
                ["unshift / shift", "начало массива", "a.unshift(x);\nconst x = a.shift();"],
                ["splice()", "вырезать или вставить", "a.splice(i, 1);\na.splice(i, 0, x);"],
                ["concat()", "склеить массивы", "a.concat(b)"],
                ["find / findIndex", "первый подходящий", "a.find((x) => x > 0);\na.findIndex((x) => x > 0);"],
                ["some / every", "хотя бы один / все", "a.some((x) => x > 0);\na.every((x) => x > 0);"],
                ["flat()", "сгладить вложенность", "a.flat()"],
                ["at()", "индекс с конца", "a.at(-1)"],
                ["fill()", "заполнить", "a.fill(0)"],
                ["Array.from()", "из строки или set", "Array.from(s);\nArray.from(set);"],
                ["копия", "не тот же массив", "const b = a.slice();\nconst c = [...a];"],
            ]],
            ["Объекты и числа", [
                ["Object.entries()", "пары ключ-значение", "Object.entries(obj)"],
                ["Object.values()", "значения", "Object.values(obj)"],
                ["Object.assign()", "скопировать поля", "Object.assign({}, obj)"],
                ["fromEntries()", "объект из пар", "Object.fromEntries(pairs)"],
                ["parseFloat()", "дробное из строки", "parseFloat(s)"],
                ["Number.isNaN()", "именно NaN", "Number.isNaN(x)"],
                ["Number.isFinite()", "конечное число", "Number.isFinite(x)"],
                ["toFixed()", "знаков после точки", "x.toFixed(2)"],
                ["BigInt", "длинное целое", "const n = BigInt(s);\nn + 1n;"],
                ["деструктуризация", "разобрать массив", "const [a, b] = arr;"],
            ]],
        ],
    };

    const LABELS = { python: "Python", cpp: "C++", java: "Java", javascript: "JavaScript" };

    function el(tag, cls, text) {
        const node = document.createElement(tag);
        if (cls) node.className = cls;
        if (text != null) node.textContent = text;
        return node;
    }

    function init() {
        const root = document.getElementById("handbook");
        if (!root) return;

        const tabs = document.getElementById("handbookTabs");
        const body = document.getElementById("handbookBody");
        const search = document.getElementById("handbookSearch");
        const langSelect = document.getElementById("id_language");

        let lang = "python";
        if (langSelect && BOOKS[langSelect.value]) lang = langSelect.value;

        Object.keys(BOOKS).forEach((key) => {
            const btn = el("button", "hb-tab", LABELS[key]);
            btn.type = "button";
            btn.dataset.lang = key;
            btn.addEventListener("click", () => {
                lang = key;
                if (langSelect && [...langSelect.options].some((o) => o.value === key)) {
                    langSelect.value = key;
                }
                paint();
            });
            tabs.appendChild(btn);
        });

        function insert(code) {
            const cm = window.codeMirrorInstance;

            // --- Вариант A: активен CodeMirror ---
            if (cm) {
                const pos = cm.getCursor();
                const line = cm.getLine(pos.line) || '';
                const isLineEmpty = line.trim() === '';

                // Если строка не пустая, добавляем перевод строки перед вставкой
                const needsNl = !isLineEmpty;
                const chunk = (needsNl ? '\n' : '') + code;

                cm.replaceRange(chunk, pos);
                cm.focus();

                const wrapper = cm.getWrapperElement();
                wrapper.classList.add('hb-inserted');
                setTimeout(() => wrapper.classList.remove('hb-inserted'), 400);
                return;
            }

            // --- Вариант B: fallback на textarea ---
            const editor = document.getElementById('id_code');
            if (!editor) return;
            const start = editor.selectionStart ?? editor.value.length;
            const end = editor.selectionEnd ?? start;
            const before = editor.value.slice(0, start);
            const after = editor.value.slice(end);
            const atLineEnd = end === editor.value.length || editor.value[end] === "\n";
            const needsNl = before.length > 0 && !before.endsWith("\n")
                && (code.includes("\n") || (start === end && atLineEnd));
            const chunk = (needsNl ? "\n" : "") + code;

            editor.value = before + chunk + after;
            const pos = before.length + chunk.length;
            editor.focus();
            editor.selectionStart = editor.selectionEnd = pos;
            editor.classList.add("hb-inserted");
            setTimeout(() => editor.classList.remove("hb-inserted"), 400);
        }

        function paint() {
            const q = (search.value || "").trim().toLowerCase();
            tabs.querySelectorAll(".hb-tab").forEach((btn) => {
                btn.classList.toggle("active", btn.dataset.lang === lang);
            });

            body.replaceChildren();
            let shown = 0;

            BOOKS[lang].forEach(([title, items], index) => {
                const matched = items.filter(([sig, hint, code]) => {
                    if (!q) return true;
                    return (sig + " " + hint + " " + code).toLowerCase().includes(q);
                });

                if (!matched.length) return;
                shown += matched.length;

                const details = document.createElement("details");
                details.className = "hb-chapter";
                details.open = Boolean(q) || index === 0;
                details.appendChild(el("summary", null, title));

                const list = el("div", "hb-list");
                matched.forEach(([sig, hint, code]) => {
                    const row = el("button", "hb-item");
                    row.type = "button";
                    row.title = "Вставить в код";
                    row.appendChild(el("code", "hb-sig", sig));
                    row.appendChild(el("span", "hb-hint", hint));
                    row.addEventListener("click", () => insert(code));
                    list.appendChild(row);
                });

                details.appendChild(list);
                body.appendChild(details);
            });

            if (!shown) body.appendChild(el("p", "hb-empty", "Ничего не нашлось"));
        }

        search.addEventListener("input", paint);
        if (langSelect) {
            langSelect.addEventListener("change", () => {
                if (BOOKS[langSelect.value]) lang = langSelect.value;
                paint();
            });
        }

        paint();
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init);
    } else {
        init();
    }
})();