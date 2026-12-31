import com.sun.source.tree.BlockTree;
import com.sun.source.tree.ClassTree;
import com.sun.source.tree.CompilationUnitTree;
import com.sun.source.tree.MethodTree;
import com.sun.source.tree.StatementTree;
import com.sun.source.tree.Tree;
import com.sun.source.tree.VariableTree;
import com.sun.source.util.JavacTask;
import com.sun.source.util.SourcePositions;
import com.sun.source.util.TreeScanner;
import com.sun.source.util.Trees;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
import java.util.List;
import javax.tools.JavaCompiler;
import javax.tools.StandardJavaFileManager;
import javax.tools.ToolProvider;

/**
 * Says which statements of a Java source file hold given lines (record 0268): for each line the statements around it,
 * innermost first, up to the member of a top-level or nested class that holds it. It parses and resolves nothing.
 *
 * <p>A local model drafted this in three rounds that did not pass the acceptance tests; this is the reviewer's version.
 */
public final class Statements {

    private record Node(String kind, long start, long end, boolean outerMember) {}

    private Statements() {}

    public static void main(String[] args) {
        try {
            System.out.println(answer(args));
        } catch (Exception e) {
            String message = e.getMessage() == null ? e.getClass().getSimpleName() : e.getMessage();
            System.out.println("{\"error\": \"" + escaped(message) + "\"}");
            System.exit(1);
        }
    }

    private static String answer(String[] args) throws Exception {
        if (args.length < 2) {
            throw new IllegalArgumentException("usage: java Statements.java <source-file> <line> [<line> ...]");
        }
        Path path = Path.of(args[0]);
        String source = Files.readString(path);
        JavaCompiler compiler = ToolProvider.getSystemJavaCompiler();
        try (StandardJavaFileManager files = compiler.getStandardFileManager(null, null, null)) {
            JavacTask task = (JavacTask) compiler.getTask(null, files, diagnostic -> {}, List.of("-proc:none"), null,
                    files.getJavaFileObjects(path));
            CompilationUnitTree unit = task.parse().iterator().next();
            SourcePositions positions = Trees.instance(task).getSourcePositions();
            List<Long> lineStarts = lineStarts(source);
            List<String> entries = new ArrayList<>();
            for (int i = 1; i < args.length; i++) {
                int line = Integer.parseInt(args[i]);
                entries.add("{\"line\": " + line + ", \"chain\": " + chain(unit, positions, source, lineStarts, line) + "}");
            }
            return "[" + String.join(", ", entries) + "]";
        }
    }

    private static List<Long> lineStarts(String source) {
        List<Long> starts = new ArrayList<>(List.of(0L));
        for (int i = 0; i < source.length(); i++) {
            if (source.charAt(i) == '\n') {
                starts.add((long) i + 1);
            }
        }
        return starts;
    }

    private static int lineOf(List<Long> lineStarts, long offset) {
        int line = 1;
        while (line < lineStarts.size() && lineStarts.get(line) <= offset) {
            line++;
        }
        return line;
    }

    /** The statements and members that overlap the line's text (leading and trailing blanks apart), innermost first. */
    private static String chain(CompilationUnitTree unit, SourcePositions positions, String source, List<Long> lineStarts, int line) {
        if (line < 1 || line > lineStarts.size()) {
            return "[]";
        }
        long first = lineStarts.get(line - 1);
        long last = line < lineStarts.size() ? lineStarts.get(line) - 1 : source.length();
        while (first < last && Character.isWhitespace(source.charAt((int) first))) {
            first++;
        }
        while (last > first && Character.isWhitespace(source.charAt((int) last - 1))) {
            last--;
        }
        if (first == last) {
            return "[]";
        }
        long from = first;
        long to = last;
        Deque<Node> found = new ArrayDeque<>();
        new TreeScanner<Void, Void>() {
            private final Deque<Tree> parents = new ArrayDeque<>();

            /** Is the class on top a top-level or nested class, and not an anonymous or local one? */
            private boolean memberClass() {
                var above = parents.iterator();
                above.next();
                Tree holder = above.hasNext() ? above.next() : null;
                return holder instanceof CompilationUnitTree || holder instanceof ClassTree;
            }

            @Override
            public Void scan(Tree tree, Void unused) {
                if (tree == null) {
                    return null;
                }
                long start = positions.getStartPosition(unit, tree);
                long end = positions.getEndPosition(unit, tree);
                if (start < 0 || end < 0 || start >= to || end <= from) {
                    return null;
                }
                Tree parent = parents.peek();
                boolean inClass = parent instanceof ClassTree;
                String kind = "";
                if (tree instanceof MethodTree || (tree instanceof VariableTree && inClass)) {
                    kind = tree.getKind().name();
                } else if (tree instanceof BlockTree) {
                    kind = inClass ? "INITIALIZER" : "";
                } else if (tree instanceof StatementTree && !(tree instanceof ClassTree)) {
                    kind = tree.getKind().name();
                }
                if (!kind.isEmpty()) {
                    found.push(new Node(kind, start, end, inClass && memberClass()));
                }
                parents.push(tree);
                super.scan(tree, unused);
                parents.pop();
                return null;
            }
        }.scan(unit, null);
        // `found` holds the nodes innermost first, but siblings on one line (two statements, a class header and a member)
        // are not a chain: keep the innermost node and then only the nodes that enclose the one kept before.
        List<String> chain = new ArrayList<>();
        Node inner = null;
        for (Node node : found) {
            if (inner != null && !(node.start() <= inner.start() && inner.end() <= node.end())) {
                continue;
            }
            inner = node;
            chain.add("{\"kind\": \"" + node.kind() + "\", \"start_line\": " + lineOf(lineStarts, node.start()) + ", \"end_line\": "
                    + lineOf(lineStarts, node.end() - 1) + ", \"start\": " + node.start() + ", \"end\": " + node.end() + "}");
            if (node.outerMember()) {
                break;
            }
        }
        boolean endsInMember = inner != null && inner.outerMember();
        return endsInMember ? "[" + String.join(", ", chain) + "]" : "[]";
    }

    private static String escaped(String text) {
        StringBuilder out = new StringBuilder();
        for (char c : text.toCharArray()) {
            if (c == '"' || c == '\\') {
                out.append('\\').append(c);
            } else if (c < 0x20) {
                out.append(String.format("\\u%04x", (int) c));
            } else {
                out.append(c);
            }
        }
        return out.toString();
    }
}
