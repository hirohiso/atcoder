import java.io.InputStream;
import java.io.PrintStream;
import java.io.PrintWriter;
import java.util.*;
import java.util.stream.IntStream;


public class Naive {
    private final PrintWriter pw;
    private final FastScanner fs;

    private static boolean debug;

    public static void main(String[] args) {
        solve(System.in, System.out);
    }

    private Naive(PrintWriter pw, FastScanner fs) {
        this.pw = pw;
        this.fs = fs;
    }

    void naive() {
        var N = fs.ni();
        var K = fs.nl();
        var An = fs.nla(N);

        var pq = new PriorityQueue<Double>();
        for (int i = 0; i < N; i++) {
            var sum = 0L;
            for (int j = i; j < N; j++) {
                sum += An[j];
                pq.add(((double) sum) / (j - i + 1));
            }
        }
        System.err.println(pq);
        var ans = 0.0;
        while (K-- > 0) {
            ans = pq.poll();
        }
        pw.println((int) Math.floor(ans));
    }


    public static void solve(InputStream in, PrintStream out) {
        PrintWriter pw = new PrintWriter(out);
        FastScanner fs = new FastScanner(in);
        try {
            new Naive(pw, fs).naive();
        } finally {
            pw.flush();
        }
    }
}
